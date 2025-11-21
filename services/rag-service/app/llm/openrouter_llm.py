import json
import logging
from typing import Any, Generator, Optional

import requests
from requests.exceptions import RequestException, Timeout

from ..models.llm import GenerationConfig, LLMResponse
from ..models.message import Message
from ..tracing.dummy_tracer import DummyTrace
from ..tracing.tracer import Tracer
from .base import BaseLLM

logger = logging.getLogger(__name__)


class OpenRouterLLM(BaseLLM):
    """
    Реализация BaseLLM для OpenAI-совместимых API (OpenRouter, OpenAI и др.).

    Поддерживает как синхронную генерацию, так и стриминг ответов.
    """

    def __init__(
        self,
        api_key: str,
        proxies: Optional[dict[str, str]] = None,
        model: str = "gpt-4o",
        base_url: str = "https://openrouter.ai/api/v1",
        timeout: int = 60,
        max_retries: int = 3,
        tracer: Optional[Tracer] = None,
    ):
        """
        Инициализация OpenRouter LLM.

        :param api_key: API ключ для доступа к сервису
        :param proxies: Прокси для HTTP запросов (опционально)
        :param model: Имя модели для использования
        :param base_url: Базовый URL API (по умолчанию OpenRouter)
        :param timeout: Таймаут запросов в секундах
        :param max_retries: Максимальное количество повторных попыток при ошибках
        :param tracer: Tracer для трассировки (опционально)
        """
        if not api_key:
            raise ValueError("API key cannot be empty")

        if not model:
            raise ValueError("Model name cannot be empty")

        self.api_key = api_key
        self.model = model
        self.base_url = base_url.rstrip("/")
        self.endpoint = f"{self.base_url}/chat/completions"
        self.proxies = proxies or {}
        self.timeout = timeout
        self.max_retries = max_retries
        self.tracer = tracer

        logger.info(f"Initialized OpenRouterLLM with model={model}, base_url={self.base_url}")

    def _headers(self) -> dict[str, str]:
        """
        Возвращает заголовки для HTTP запросов.

        :returns: Словарь с заголовками авторизации и типа контента
        """
        return {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
        }

    def _merge_config_kwargs(
        self, config: Optional[GenerationConfig] = None, **kwargs
    ) -> dict[str, Any]:
        """
        Объединяет конфигурацию и дополнительные параметры.

        :param config: Конфигурация генерации
        :param kwargs: Дополнительные параметры (имеют приоритет над config)
        :returns: Объединенный словарь параметров
        """
        request_kwargs: dict[str, Any] = {}
        if config:
            request_kwargs.update(config.to_kwargs())
        request_kwargs.update(kwargs)
        return request_kwargs

    def _parse_response(self, data: dict[str, Any]) -> LLMResponse:
        """
        Парсит ответ API и создает LLMResponse.

        :param data: JSON ответ от API
        :returns: Объект LLMResponse с данными ответа
        :raises ValueError: Если структура ответа неверна
        """
        try:
            choices = data.get("choices", [])
            if not choices:
                raise ValueError("No choices in API response")

            choice = choices[0]
            message = choice.get("message", {})
            message_content = message.get("content", "")

            if not message_content:
                logger.warning("Empty content in API response")

            return LLMResponse(
                content=message_content,
                model=data.get("model", self.model),
                usage=data.get("usage"),
                finish_reason=choice.get("finish_reason"),
                metadata={
                    "response_id": data.get("id"),
                    "created": data.get("created"),
                },
            )
        except (KeyError, IndexError) as e:
            logger.error(f"Failed to parse API response: {e}, data: {data}")
            raise ValueError(f"Invalid API response structure: {e}") from e

    def _make_request(self, payload: dict[str, Any], stream: bool = False) -> requests.Response:
        """
        Выполняет HTTP запрос к API с обработкой ошибок и retry логикой.

        :param payload: Данные для отправки
        :param stream: Включить стриминг ответа
        :returns: Response объект
        :raises RequestException: При ошибках запроса
        """

        for attempt in range(1, self.max_retries + 1):
            try:
                logger.debug(
                    f"Making request (attempt {attempt}/{self.max_retries}): "
                    f"model={payload.get('model')}, stream={stream}"
                )

                response = requests.post(
                    self.endpoint,
                    json=payload,
                    headers=self._headers(),
                    proxies=self.proxies if self.proxies else None,
                    timeout=self.timeout,
                    stream=stream,
                )

                response.raise_for_status()

                if response.encoding is None or response.encoding.lower() != "utf-8":
                    response.encoding = "utf-8"
                return response

            except Timeout as e:
                last_exception = e
                logger.warning(f"Request timeout (attempt {attempt}/{self.max_retries}): {e}")
                if attempt == self.max_retries:
                    raise

            except RequestException as e:
                last_exception = e
                logger.error(f"Request failed (attempt {attempt}/{self.max_retries}): {e}")

                if hasattr(e, "response") and e.response is not None:
                    status_code = e.response.status_code
                    if 400 <= status_code < 500:
                        raise

                if attempt == self.max_retries:
                    raise

        if last_exception:
            raise last_exception

        raise RuntimeError("Failed to make request after all retries")

    def generate(
        self, prompt: str, config: Optional[GenerationConfig] = None, **kwargs
    ) -> LLMResponse:
        if not prompt or not prompt.strip():
            raise ValueError("Prompt cannot be empty")

        request_kwargs = self._merge_config_kwargs(config, **kwargs)

        trace = self.tracer.get_current_trace() if self.tracer else DummyTrace("no-tracer")

        payload = {
            "model": self.model,
            "messages": [{"role": "user", "content": prompt}],
            **request_kwargs,
        }

        logger.debug(f"Generating response for prompt (length={len(prompt)})")

        with trace.start_span(
            name="llm.generate",
            as_type="generation",
            input=prompt,
            model=self.model,
            model_parameters=request_kwargs,
            metadata={
                "prompt_length": len(prompt),
            },
        ) as span:
            try:
                response = self._make_request(payload, stream=False)
                data = response.json()
                result = self._parse_response(data)

                span.set_attributes(
                    {
                        "output": result.content,
                        "response_length": len(result.content),
                        "finish_reason": result.finish_reason,
                    }
                )

                if result.usage:
                    span.set_attribute("usage_details", result.usage)

                logger.info(
                    f"Generated response: model={result.model}, "
                    f"tokens={result.total_tokens}, "
                    f"finish_reason={result.finish_reason}"
                )

                return result

            except RequestException as e:
                span.set_attribute("error_type", type(e).__name__)
                logger.error(f"Failed to generate response: {e}")
                raise
            except ValueError as e:
                span.set_attribute("error_type", type(e).__name__)
                logger.error(f"Invalid response format: {e}")
                raise

    def generate_stream(
        self, prompt: str, config: Optional[GenerationConfig] = None, **kwargs
    ) -> Generator[str, None, None]:
        if not prompt or not prompt.strip():
            raise ValueError("Prompt cannot be empty")

        request_kwargs = self._merge_config_kwargs(config, **kwargs)
        request_kwargs["stream"] = True

        trace = self.tracer.get_current_trace() if self.tracer else DummyTrace("no-tracer")

        payload = {
            "model": self.model,
            "messages": [{"role": "user", "content": prompt}],
            **request_kwargs,
        }

        logger.debug(f"Starting stream generation for prompt (length={len(prompt)})")

        full_content = []
        chunk_count = 0
        usage_info = None

        with trace.start_span(
            name="llm.generate_stream",
            as_type="generation",
            input=prompt,
            model=self.model,
            model_parameters=request_kwargs,
            metadata={
                "prompt_length": len(prompt),
                "streaming": True,
            },
        ) as span:
            try:
                response = self._make_request(payload, stream=True)

                for line in response.iter_lines(decode_unicode=True):
                    if not line:
                        continue

                    if not line.startswith("data: "):
                        continue

                    data_str = line[len("data: ") :].strip()

                    if data_str == "[DONE]":
                        logger.debug(f"Stream completed: {chunk_count} chunks")
                        break

                    try:
                        chunk_data = json.loads(data_str)

                        if "usage" in chunk_data:
                            usage_info = chunk_data["usage"]

                        choices = chunk_data.get("choices", [])
                        if not choices:
                            continue

                        delta = choices[0].get("delta", {})
                        content = delta.get("content")

                        if content:
                            if isinstance(content, bytes):
                                content = content.decode("utf-8")
                            elif not isinstance(content, str):
                                content = str(content)

                            full_content.append(content)
                            chunk_count += 1
                            yield content

                    except json.JSONDecodeError as e:
                        logger.warning(f"Failed to parse stream chunk: {e}, data: {data_str[:100]}")
                        continue
                    except (KeyError, IndexError) as e:
                        logger.warning(f"Unexpected stream chunk structure: {e}")
                        continue

                complete_content = "".join(full_content)
                span.set_attributes(
                    {
                        "output": complete_content,
                        "response_length": len(complete_content),
                        "chunk_count": chunk_count,
                    }
                )

                if usage_info:
                    span.set_attribute("usage_details", usage_info)

            except RequestException as e:
                span.set_attribute("error_type", type(e).__name__)
                logger.error(f"Failed to stream response: {e}")
                raise

    def chat(
        self,
        messages: list[Message],
        config: Optional[GenerationConfig] = None,
        **kwargs,
    ) -> LLMResponse:
        if not messages:
            raise ValueError("Messages list cannot be empty")

        trace = self.tracer.get_current_trace() if self.tracer else DummyTrace("no-tracer")

        request_kwargs = self._merge_config_kwargs(config, **kwargs)

        # Преобразуем Message в словари для API
        messages_dict = [msg.to_dict() for msg in messages]

        payload = {
            "model": self.model,
            "messages": messages_dict,
            **request_kwargs,
        }

        logger.debug(
            f"Chat request: {len(messages)} messages, "
            f"last_role={messages[-1].role.value if messages else 'unknown'}"
        )

        last_message = messages[-1].content if messages else ""
        with trace.start_span(
            name="llm.chat",
            as_type="generation",
            input=last_message,
            model=self.model,
            model_parameters=request_kwargs,
            metadata={
                "messages_count": len(messages),
                "history": [msg.to_dict() for msg in messages],
            },
        ) as span:
            try:
                response = self._make_request(payload, stream=False)
                data = response.json()
                result = self._parse_response(data)

                span.set_attributes(
                    {
                        "output": result.content,
                        "response_length": len(result.content),
                        "finish_reason": result.finish_reason,
                    }
                )

                if result.usage:
                    span.set_attribute("usage_details", result.usage)

                logger.info(
                    f"Chat response: tokens={result.total_tokens}, "
                    f"finish_reason={result.finish_reason}"
                )

                return result

            except RequestException as e:
                span.set_attribute("error_type", type(e).__name__)
                logger.error(f"Failed to get chat response: {e}")
                raise
            except ValueError as e:
                span.set_attribute("error_type", type(e).__name__)
                logger.error(f"Invalid response format: {e}")
                raise

    def chat_stream(
        self,
        messages: list[Message],
        config: Optional[GenerationConfig] = None,
        **kwargs,
    ) -> Generator[str, None, None]:
        if not messages:
            raise ValueError("Messages list cannot be empty")

        trace = self.tracer.get_current_trace() if self.tracer else DummyTrace("no-tracer")

        request_kwargs = self._merge_config_kwargs(config, **kwargs)
        request_kwargs["stream"] = True

        messages_dict = [msg.to_dict() for msg in messages]

        payload = {
            "model": self.model,
            "messages": messages_dict,
            **request_kwargs,
        }

        logger.debug(
            f"Starting chat stream: {len(messages)} messages, "
            f"last_role={messages[-1].role.value if messages else 'unknown'}"
        )

        full_content = []
        chunk_count = 0
        usage_info = None

        last_message = messages[-1].content if messages else ""
        with trace.start_span(
            name="llm.chat_stream",
            as_type="generation",
            input=last_message,
            model=self.model,
            model_parameters=request_kwargs,
            metadata={
                "messages_count": len(messages),
                "history": [msg.to_dict() for msg in messages],
                "streaming": True,
            },
        ) as span:
            try:
                response = self._make_request(payload, stream=True)

                for line in response.iter_lines(decode_unicode=True):
                    if not line:
                        continue

                    if not line.startswith("data: "):
                        continue

                    data_str = line[len("data: ") :].strip()

                    if data_str == "[DONE]":
                        logger.debug(f"Chat stream completed: {chunk_count} chunks")
                        break

                    try:
                        chunk_data = json.loads(data_str)

                        if "usage" in chunk_data:
                            usage_info = chunk_data["usage"]

                        choices = chunk_data.get("choices", [])
                        if not choices:
                            continue

                        delta = choices[0].get("delta", {})
                        content = delta.get("content")

                        if content:
                            if isinstance(content, bytes):
                                content = content.decode("utf-8")
                            elif not isinstance(content, str):
                                content = str(content)

                            full_content.append(content)
                            chunk_count += 1
                            yield content

                    except json.JSONDecodeError as e:
                        logger.warning(f"Failed to parse stream chunk: {e}, data: {data_str[:100]}")
                        continue
                    except (KeyError, IndexError) as e:
                        logger.warning(f"Unexpected stream chunk structure: {e}")
                        continue

                complete_content = "".join(full_content)
                span.set_attributes(
                    {
                        "output": complete_content,
                        "response_length": len(complete_content),
                        "chunk_count": chunk_count,
                    }
                )

                if usage_info:
                    span.set_attribute("usage_details", usage_info)

            except RequestException as e:
                span.set_attribute("error_type", type(e).__name__)
                logger.error(f"Failed to stream chat response: {e}")
                raise

    def get_model_name(self) -> str:
        return self.model
