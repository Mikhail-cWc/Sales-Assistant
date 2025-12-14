import json
import logging
from typing import Any, AsyncGenerator, Optional

import httpx

from ..models.llm import GenerationConfig, LLMResponse
from ..models.message import Message
from .base import BaseLLM

logger = logging.getLogger(__name__)


class OpenRouterLLM(BaseLLM):

    def __init__(
        self,
        api_key: str,
        model: str = "gpt-4o",
        base_url: str = "https://openrouter.ai/api/v1",
        timeout: int = 60,
        max_retries: int = 3,
    ):
        """
        Инициализация OpenRouter LLM.

        :param api_key: API ключ для доступа к сервису
        :param model: Имя модели для использования
        :param base_url: Базовый URL API (по умолчанию OpenRouter)
        :param timeout: Таймаут запросов в секундах
        :param max_retries: Максимальное количество повторных попыток при ошибках
        """
        if not api_key:
            raise ValueError("API key cannot be empty")

        if not model:
            raise ValueError("Model name cannot be empty")

        self.api_key = api_key
        self.model = model
        self.base_url = base_url.rstrip("/")
        self.endpoint = f"{self.base_url}/chat/completions"
        self.timeout = timeout
        self.max_retries = max_retries

        # HTTP client для переиспользования соединений
        self._client: Optional[httpx.AsyncClient] = None

        logger.info(f"Initialized OpenRouterLLM with model={model}, base_url={self.base_url}")

    def _headers(self) -> dict[str, str]:
        return {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
        }

    def _merge_config_kwargs(
        self, config: Optional[GenerationConfig] = None, **kwargs
    ) -> dict[str, Any]:

        request_kwargs: dict[str, Any] = {}
        if config:
            request_kwargs.update(config.to_kwargs())
        request_kwargs.update(kwargs)
        return request_kwargs

    def _parse_response(self, data: dict[str, Any]) -> LLMResponse:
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

    def _get_client(self) -> httpx.AsyncClient:
        """
        Получает или создает HTTP клиент.

        :returns: HTTP клиент
        """
        if self._client is None:
            self._client = httpx.AsyncClient(
                timeout=self.timeout,
                limits=httpx.Limits(max_keepalive_connections=20, max_connections=100),
            )
        return self._client

    async def _make_request(self, payload: dict[str, Any], stream: bool = False) -> httpx.Response:
        """
        Выполняет асинхронный HTTP запрос с повторными попытками.

        :param payload: Данные для отправки
        :param stream: Использовать ли streaming
        :returns: HTTP ответ
        """
        last_exception = None
        client = self._get_client()

        for attempt in range(1, self.max_retries + 1):
            try:
                logger.debug(
                    f"Making async request (attempt {attempt}/{self.max_retries}): "
                    f"model={payload.get('model')}, stream={stream}"
                )

                response = await client.post(
                    self.endpoint,
                    json=payload,
                    headers=self._headers(),
                    timeout=self.timeout,
                )

                response.raise_for_status()
                return response

            except httpx.TimeoutException as e:
                last_exception = e
                logger.warning(f"Request timeout (attempt {attempt}/{self.max_retries}): {e}")
                if attempt == self.max_retries:
                    raise

            except httpx.HTTPStatusError as e:
                last_exception = e
                logger.error(f"Request failed (attempt {attempt}/{self.max_retries}): {e}")

                status_code = e.response.status_code
                if 400 <= status_code < 500:
                    raise

                if attempt == self.max_retries:
                    raise

            except httpx.RequestError as e:
                last_exception = e
                logger.error(f"Request error (attempt {attempt}/{self.max_retries}): {e}")

                if attempt == self.max_retries:
                    raise

        if last_exception:
            raise last_exception

        raise RuntimeError("Failed to make request after all retries")

    async def _make_stream_request(self, payload: dict[str, Any]) -> AsyncGenerator[str, None]:
        """
        Выполняет streaming HTTP запрос.

        :param payload: Данные для отправки
        :yields: Чанки данных из потока
        """
        client = self._get_client()
        last_exception = None

        for attempt in range(1, self.max_retries + 1):
            try:
                logger.debug(
                    f"Making async stream request (attempt {attempt}/{self.max_retries}): "
                    f"model={payload.get('model')}"
                )

                async with client.stream(
                    "POST",
                    self.endpoint,
                    json=payload,
                    headers=self._headers(),
                    timeout=self.timeout,
                ) as response:
                    response.raise_for_status()

                    async for line in response.aiter_lines():
                        if not line:
                            continue

                        if not line.startswith("data: "):
                            continue

                        data_str = line[len("data: ") :].strip()

                        if data_str == "[DONE]":
                            return

                        try:
                            chunk_data = json.loads(data_str)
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

                                yield content

                        except json.JSONDecodeError as e:
                            logger.warning(
                                f"Failed to parse stream chunk: {e}, data: {data_str[:100]}"
                            )
                            continue
                        except (KeyError, IndexError) as e:
                            logger.warning(f"Unexpected stream chunk structure: {e}")
                            continue

                return

            except httpx.TimeoutException as e:
                last_exception = e
                logger.warning(f"Stream timeout (attempt {attempt}/{self.max_retries}): {e}")
                if attempt == self.max_retries:
                    raise

            except httpx.HTTPStatusError as e:
                last_exception = e
                logger.error(f"Stream failed (attempt {attempt}/{self.max_retries}): {e}")

                status_code = e.response.status_code
                if 400 <= status_code < 500:
                    raise

                if attempt == self.max_retries:
                    raise

            except httpx.RequestError as e:
                last_exception = e
                logger.error(f"Stream error (attempt {attempt}/{self.max_retries}): {e}")

                if attempt == self.max_retries:
                    raise

        if last_exception:
            raise last_exception

        raise RuntimeError("Failed to make stream request after all retries")

    async def generate(
        self, prompt: str, config: Optional[GenerationConfig] = None, **kwargs
    ) -> LLMResponse:
        """
        Генерация ответа на одиночный текстовый запрос.

        :param prompt: Текст запроса (инструкции, вопрос и т.д.)
        :param config: Конфигурация генерации (опционально)
        :param kwargs: Дополнительные параметры для модели (переопределяют config)
        :returns: Ответ модели с метаданными
        """
        if not prompt or not prompt.strip():
            raise ValueError("Prompt cannot be empty")

        request_kwargs = self._merge_config_kwargs(config, **kwargs)

        payload = {
            "model": self.model,
            "messages": [{"role": "user", "content": prompt}],
            **request_kwargs,
        }

        logger.debug(f"Generating response for prompt (length={len(prompt)})")

        try:
            response = await self._make_request(payload, stream=False)
            data = response.json()
            result = self._parse_response(data)

            logger.info(
                f"Generated response: model={result.model}, "
                f"tokens={result.total_tokens}, "
                f"finish_reason={result.finish_reason}"
            )

            return result

        except httpx.HTTPError as e:
            logger.error(f"Failed to generate response: {e}")
            raise
        except ValueError as e:
            logger.error(f"Invalid response format: {e}")
            raise

    async def generate_stream(
        self, prompt: str, config: Optional[GenerationConfig] = None, **kwargs
    ) -> AsyncGenerator[str, None]:
        """
        Генерация ответа с потоковой передачей.

        :param prompt: Текст запроса (инструкции, вопрос и т.д.)
        :param config: Конфигурация генерации (опционально)
        :param kwargs: Дополнительные параметры для модели (переопределяют config)
        :yields: Чанки текста
        """
        if not prompt or not prompt.strip():
            raise ValueError("Prompt cannot be empty")

        request_kwargs = self._merge_config_kwargs(config, **kwargs)
        request_kwargs["stream"] = True

        payload = {
            "model": self.model,
            "messages": [{"role": "user", "content": prompt}],
            **request_kwargs,
        }

        logger.debug(f"Starting stream generation for prompt (length={len(prompt)})")

        async for chunk in self._make_stream_request(payload):
            yield chunk

    async def chat(
        self,
        messages: list[Message],
        config: Optional[GenerationConfig] = None,
        **kwargs,
    ) -> LLMResponse:
        """
        Ведение диалога в формате Chat API.

        :param messages: История сообщений
        :param config: Конфигурация генерации (опционально)
        :param kwargs: Дополнительные параметры (переопределяют config)
        :returns: Ответ ассистента с метаданными
        """
        if not messages:
            raise ValueError("Messages list cannot be empty")

        request_kwargs = self._merge_config_kwargs(config, **kwargs)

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

        try:
            response = await self._make_request(payload, stream=False)
            data = response.json()
            result = self._parse_response(data)

            logger.info(
                f"Chat response: tokens={result.total_tokens}, "
                f"finish_reason={result.finish_reason}"
            )

            return result

        except httpx.HTTPError as e:
            logger.error(f"Failed to get chat response: {e}")
            raise
        except ValueError as e:
            logger.error(f"Invalid response format: {e}")
            raise

    async def chat_stream(
        self,
        messages: list[Message],
        config: Optional[GenerationConfig] = None,
        **kwargs,
    ) -> AsyncGenerator[str, None]:
        """
        Ведение диалога в формате Chat API с потоковой передачей.

        :param messages: История сообщений
        :param config: Конфигурация генерации (опционально)
        :param kwargs: Дополнительные параметры (переопределяют config)
        :yields: Чанки текста
        """
        if not messages:
            raise ValueError("Messages list cannot be empty")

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

        async for chunk in self._make_stream_request(payload):
            yield chunk

    async def __aenter__(self):
        """Поддержка async context manager для закрытия клиента."""
        return self

    async def __aexit__(self, exc_type, exc_val, exc_tb):
        """Закрытие клиента при выходе из context manager."""
        if self._client:
            await self._client.aclose()
            self._client = None

    def get_model_name(self) -> str:
        return self.model
