import contextvars
import logging
from functools import wraps
from typing import Any, Callable, Optional

from langfuse import Langfuse, LangfuseGeneration

from .dummy_tracer import DummySpan, DummyTrace

logger = logging.getLogger(__name__)

# Context variable для хранения текущего trace/span в thread-safe режиме
_current_trace: contextvars.ContextVar[Optional["Trace"]] = contextvars.ContextVar(
    "_current_trace", default=None
)
_current_span: contextvars.ContextVar[Optional["Span"]] = contextvars.ContextVar(
    "_current_span", default=None
)

# Максимальный размер строковых значений для атрибутов
_MAX_ATTRIBUTE_SIZE = 10000


def _truncate_value(value: Any, max_size: int) -> Any:
    """
    Обрезает строковые значения до максимального размера.

    :param value: Значение для обрезки
    :param max_size: Максимальный размер
    :returns: Обрезанное значение
    """
    if isinstance(value, str) and len(value) > max_size:
        return value[:max_size] + f"... (truncated, original length: {len(value)})"
    return value


def _get_current_metadata(observation: Any) -> dict[str, Any]:
    """
    Получает текущие metadata из observation.

    :param observation: Langfuse observation объект
    :returns: Словарь metadata
    """
    try:
        if hasattr(observation, "metadata") and observation.metadata:
            if isinstance(observation.metadata, dict):
                return dict(observation.metadata)
    except Exception:
        pass
    return {}


class Tracer:
    """
    Tracer для создания и управления traces в Langfuse.
    """

    def __init__(
        self,
        secret_key: str,
        public_key: Optional[str] = None,
        host: str = "https://cloud.langfuse.com",
        enabled: bool = True,
        service_name: str = "rag-service",
        max_attribute_size: int = _MAX_ATTRIBUTE_SIZE,
    ):
        """
        Инициализация Tracer.

        :param secret_key: Секретный ключ Langfuse
        :param public_key: Публичный ключ Langfuse (опционально)
        :param host: URL Langfuse сервера
        :param enabled: Включен ли трейсинг
        :param service_name: Имя сервиса
        :param max_attribute_size: Максимальный размер строковых атрибутов
        """
        self.service_name = service_name
        self.enabled = enabled
        self.max_attribute_size = max_attribute_size

        if not enabled:
            logger.info("Tracing is disabled")
            self.langfuse = None
            return

        if not secret_key:
            logger.warning("Langfuse secret_key is not provided, tracing will be disabled")
            self.enabled = False
            self.langfuse = None
            return

        try:
            self.langfuse = Langfuse(
                secret_key=secret_key,
                public_key=public_key,
                host=host,
            )
            logger.info(f"Tracer initialized for service: {service_name}, host: {host}")
        except Exception as e:
            logger.error(f"Failed to initialize Langfuse client: {e}", exc_info=True)
            self.enabled = False
            self.langfuse = None

    def start_trace(
        self,
        name: str,
        as_type: str = "span",
        user_id: Optional[str] = None,
        session_id: Optional[str] = None,
        metadata: Optional[dict[str, Any]] = None,
        **kwargs: Any,
    ) -> "Trace":
        """
        Начинает новый trace.

        :param name: Имя trace
        :param as_type: Тип наблюдения (https://langfuse.com/docs/observability/features/observation-types)
        :param user_id: ID пользователя (опционально)
        :param session_id: ID сессии (опционально)
        :param metadata: Метаданные trace
        :param kwargs: Дополнительные параметры
        :returns: Объект Trace
        """
        if not self.enabled or not self.langfuse:
            return DummyTrace(name=name)

        try:
            trace = self.langfuse.start_observation(
                as_type=as_type,
                name=name,
                # user_id=user_id,
                # session_id=session_id,
                metadata=metadata,
                **kwargs,
            )
            trace_obj = Trace(
                name=name,
                trace=trace,
                enabled=True,
                max_attribute_size=self.max_attribute_size,
            )
            _current_trace.set(trace_obj)

            logger.debug(f"Started trace: {name}")
            return trace_obj
        except Exception as e:
            logger.error(f"Failed to start trace: {e}", exc_info=True)
            return DummyTrace(name=name)

    def get_current_trace(self) -> "Trace | DummyTrace":
        """
        Получает текущий trace из context.

        :returns: Текущий trace или DummyTrace если трейсинг отключен
        """
        trace = _current_trace.get()
        if trace is None:
            return DummyTrace(name="no-trace")
        return trace

    def get_current_span(self) -> Optional["Span"]:
        """
        Получает текущий span из context.

        :returns: Текущий span или None
        """
        return _current_span.get()

    def flush(self) -> None:
        """
        Принудительно отправляет все ожидающие spans в Langfuse API.

        Этот метод можно вызвать для немедленной отправки данных без ожидания
        автоматического flush интервала.
        """
        if not self.enabled or not self.langfuse:
            return

        try:
            self.langfuse.flush()
            logger.debug("Flushed traces to Langfuse")
        except Exception as e:
            logger.error(f"Failed to flush traces: {e}", exc_info=True)

    def trace_function(
        self,
        name: Optional[str] = None,
        as_type: str = "span",
        metadata: Optional[dict[str, Any]] = None,
    ) -> Callable:
        """
        Декоратор для автоматической трассировки функций.

        :param name: Имя trace (по умолчанию используется имя функции)
        :param as_type: Тип наблюдения
        :param metadata: Метаданные trace
        :returns: Декорированная функция
        """

        def decorator(func: Callable) -> Callable:
            @wraps(func)
            def wrapper(*args, **kwargs):
                trace_name = name or f"{func.__module__}.{func.__name__}"
                trace = self.get_current_trace()

                if trace:
                    with trace.start_span(name=trace_name, metadata=metadata):
                        return func(*args, **kwargs)
                else:
                    with self.start_trace(name=trace_name, as_type=as_type, metadata=metadata):
                        return func(*args, **kwargs)

            return wrapper

        return decorator


class Trace:
    """
    Обертка над Langfuse Trace.
    """

    def __init__(
        self,
        name: str,
        trace: Optional[LangfuseGeneration] = None,
        enabled: bool = True,
        max_attribute_size: int = _MAX_ATTRIBUTE_SIZE,
    ):
        """
        Инициализация Trace.

        :param name: Имя trace
        :param trace: Langfuse trace объект
        :param enabled: Включен ли трейсинг
        :param max_attribute_size: Максимальный размер строковых атрибутов
        """
        self.name = name
        self._trace = trace
        self.enabled = enabled
        self.max_attribute_size = max_attribute_size
        self._parent_span: Optional["Span"] = None

    def start_span(
        self,
        name: str,
        as_type: str = "span",
        metadata: Optional[dict[str, Any]] = None,
        **kwargs: Any,
    ) -> "Span":
        """
        Начинает новый span внутри trace.

        :param name: Имя span
        :param metadata: Метаданные span
        :param kwargs: Дополнительные параметры
        :returns: Объект Span
        """
        if not self.enabled or not self._trace:
            return DummySpan(name=name)

        try:
            # Сохраняем текущий span как родительский
            parent_span = _current_span.get()

            # Если есть родительский span, создаем observation как дочерний для него
            # Иначе создаем как дочерний для trace
            if parent_span and parent_span._span:
                span = parent_span._span.start_observation(
                    as_type=as_type,
                    name=name,
                    metadata=metadata,
                    **kwargs,
                )
            else:
                span = self._trace.start_observation(
                    as_type=as_type,
                    name=name,
                    metadata=metadata,
                    **kwargs,
                )
            span_obj = Span(
                name=name,
                span=span,
                enabled=True,
                parent_span=parent_span,
                max_attribute_size=self.max_attribute_size,
            )
            _current_span.set(span_obj)
            logger.debug(f"Started span: {name}")
            return span_obj
        except Exception as e:
            logger.error(f"Failed to start span: {e}", exc_info=True)
            return DummySpan(name=name)

    def set_attribute(self, key: str, value: Any) -> None:
        """
        Устанавливает атрибут trace.

        :param key: Ключ атрибута
        :param value: Значение атрибута
        """
        if not self.enabled or not self._trace:
            return

        try:
            value = _truncate_value(value, self.max_attribute_size)

            # Список стандартных параметров Langfuse
            standard_params = {
                "input",
                "output",
                "level",
                "status_message",
                "version",
                "metadata",
                "name",
                "completion_start_time",
                "model",
                "model_parameters",
                "model_parameters",
                "usage_details",
                "cost_details",
                "prompt",
            }

            if key in standard_params:
                try:
                    self._trace.update(**{key: value})
                    return
                except Exception:
                    pass

            current_metadata = _get_current_metadata(self._trace)
            current_metadata[key] = value
            self._trace.update(metadata=current_metadata)
        except Exception as e:
            logger.error(f"Failed to set trace attribute '{key}': {e}", exc_info=True)

    def set_attributes(self, attributes: dict[str, Any]) -> None:
        """
        Устанавливает атрибуты trace.

        :param attributes: Атрибуты trace
        """
        if not self.enabled or not self._trace:
            return
        for key, value in attributes.items():
            self.set_attribute(key, value)

    def set_status(self, status: str, description: Optional[str] = None) -> None:
        """
        Устанавливает статус trace.

        :param status: Статус (например, "success", "error")
        :param description: Описание статуса
        """
        if not self.enabled or not self._trace:
            return

        try:
            self.set_attribute("status", status)
            if description:
                self.set_attribute("status_message", description)
            if status == "error":
                self.set_attribute("level", "ERROR")
        except Exception as e:
            logger.error(f"Failed to set trace status: {e}", exc_info=True)

    def end(self, **kwargs: Any) -> None:
        """
        Завершает trace.

        :param kwargs: Дополнительные параметры
        """
        if not self.enabled or not self._trace:
            return

        try:
            self.set_attributes(attributes=kwargs)
            self._trace.end()
            _current_trace.set(None)
            logger.debug(f"Ended trace: {self.name}")
        except Exception as e:
            logger.error(f"Failed to end trace: {e}", exc_info=True)

    def __enter__(self):
        """Вход в контекстный менеджер."""
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        """Выход из контекстного менеджера."""
        if exc_type is not None:
            self.set_attribute("level", "ERROR")
            self.set_status("error")
            if exc_val:
                self.set_attribute("status_message", str(exc_val))
        else:
            self.set_status("success")
        self.end()


class Span:
    """
    Обертка над Langfuse Span.
    """

    def __init__(
        self,
        name: str,
        span: Optional[Any] = None,
        enabled: bool = True,
        parent_span: Optional["Span"] = None,
        max_attribute_size: int = _MAX_ATTRIBUTE_SIZE,
    ):
        """
        Инициализация Span.

        :param name: Имя span
        :param span: Langfuse span объект
        :param enabled: Включен ли трейсинг
        :param parent_span: Родительский span (для восстановления контекста)
        :param max_attribute_size: Максимальный размер строковых атрибутов
        """
        self.name = name
        self._span = span
        self.enabled = enabled
        self._parent_span = parent_span
        self.max_attribute_size = max_attribute_size

    def set_attribute(self, key: str, value: Any) -> None:
        """
        Устанавливает атрибут span.

        :param key: Ключ атрибута
        :param value: Значение атрибута
        """
        if not self.enabled or not self._span:
            return

        try:
            value = _truncate_value(value, self.max_attribute_size)

            standard_params = {
                "input",
                "output",
                "level",
                "status_message",
                "version",
                "metadata",
                "name",
                "completion_start_time",
                "model",
                "model_parameters",
                "model_parameters",
                "usage_details",
                "cost_details",
                "prompt",
            }

            if key in standard_params:
                try:
                    self._span.update(**{key: value})
                    return
                except Exception:
                    pass

            current_metadata = _get_current_metadata(self._span)
            current_metadata[key] = value
            self._span.update(metadata=current_metadata)
        except Exception as e:
            logger.error(f"Failed to set span attribute '{key}': {e}", exc_info=True)

    def set_attributes(self, attributes: dict[str, Any]) -> None:
        """
        Устанавливает атрибуты span.

        :param attributes: Атрибуты span
        """
        if not self.enabled or not self._span:
            return
        for key, value in attributes.items():
            self.set_attribute(key, value)

    def set_status(self, status: str, description: Optional[str] = None) -> None:
        """
        Устанавливает статус span.

        :param status: Статус (например, "success", "error")
        :param description: Описание статуса
        """
        if not self.enabled or not self._span:
            return

        try:
            self.set_attribute("status", status)
            if description:
                self.set_attribute("status_message", description)
        except Exception as e:
            logger.error(f"Failed to set span status: {e}", exc_info=True)

    def end(self, **kwargs: Any) -> None:
        """
        Завершает span.

        :param kwargs: Дополнительные параметры
        """
        if not self.enabled or not self._span:
            return

        try:
            self.set_attributes(attributes=kwargs)
            self._span.end()
            # Восстанавливаем родительский span в контексте
            _current_span.set(self._parent_span)
            logger.debug(f"Ended span: {self.name}")
        except Exception as e:
            logger.error(f"Failed to end span: {e}", exc_info=True)
            # Все равно восстанавливаем контекст
            _current_span.set(self._parent_span)

    def __enter__(self):
        """Вход в контекстный менеджер."""
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        """Выход из контекстного менеджера."""
        if exc_type is not None:
            self.set_status("error", str(exc_val))
            if exc_val:
                self.set_attribute("status_message", str(exc_val))
        else:
            self.set_status("success")
        self.end()
