from typing import Any, Optional


class DummyTrace:
    """
    Dummy Trace, который ничего не делает.

    Используется когда трейсинг отключен для избежания проверок if/else.
    Имеет тот же интерфейс, что и Trace, но все методы являются no-op.
    """

    def __init__(self, name: str):
        """
        Инициализация DummyTrace.

        :param name: Имя trace
        """
        self.name = name
        self.enabled = False

    def start_span(
        self,
        name: str,
        as_type: str = "span",
        metadata: Optional[dict[str, Any]] = None,
        **kwargs: Any,
    ) -> "DummySpan":
        """
        Начинает новый dummy span.

        :param name: Имя span
        :param as_type: Тип наблюдения
        :param metadata: Метаданные span
        :param kwargs: Дополнительные параметры
        :returns: DummySpan объект
        """
        return DummySpan(name)

    def set_attribute(self, key: str, value: Any) -> None:
        """
        Ничего не делает.

        :param key: Ключ атрибута
        :param value: Значение атрибута
        """
        pass

    def set_attributes(self, attributes: dict[str, Any]) -> None:
        """
        Ничего не делает.

        :param attributes: Атрибуты trace
        """
        pass

    def set_status(self, status: str, description: Optional[str] = None) -> None:
        """
        Ничего не делает.

        :param status: Статус
        :param description: Описание статуса
        """
        pass

    def end(self, **kwargs: Any) -> None:
        """
        Ничего не делает.

        :param kwargs: Дополнительные параметры
        """
        pass

    def __enter__(self):
        """
        Вход в контекстный менеджер.

        :returns: Сам объект
        """
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        """
        Выход из контекстного менеджера.

        :param exc_type: Тип исключения
        :param exc_val: Значение исключения
        :param exc_tb: Traceback
        """
        pass


class DummySpan:
    """
    Dummy Span, который ничего не делает.

    Используется когда трейсинг отключен для избежания проверок if/else.
    Имеет тот же интерфейс, что и Span, но все методы являются no-op.
    """

    def __init__(self, name: str):
        """
        Инициализация DummySpan.

        :param name: Имя span
        """
        self.name = name
        self.enabled = False

    def set_attribute(self, key: str, value: Any) -> None:
        """
        Ничего не делает.

        :param key: Ключ атрибута
        :param value: Значение атрибута
        """
        pass

    def set_attributes(self, attributes: dict[str, Any]) -> None:
        """
        Ничего не делает.

        :param attributes: Атрибуты span
        """
        pass

    def set_status(self, status: str, description: Optional[str] = None) -> None:
        """
        Ничего не делает.

        :param status: Статус
        :param description: Описание статуса
        """
        pass

    def end(self, **kwargs: Any) -> None:
        """
        Ничего не делает.

        :param kwargs: Дополнительные параметры
        """
        pass

    def __enter__(self):
        """
        Вход в контекстный менеджер.

        :returns: Сам объект
        """
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        """
        Выход из контекстного менеджера.

        :param exc_type: Тип исключения
        :param exc_val: Значение исключения
        :param exc_tb: Traceback
        """
        pass
