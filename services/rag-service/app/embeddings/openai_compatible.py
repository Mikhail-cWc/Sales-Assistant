import logging
from typing import Any, Optional

import requests
from requests.exceptions import RequestException, Timeout

from ..tracing.dummy_tracer import DummyTrace
from ..tracing.tracer import Tracer
from .base import BaseEmbeddings

logger = logging.getLogger(__name__)


class OpenAICompatibleEmbeddings(BaseEmbeddings):
    """
    Реализация BaseEmbeddings для OpenAI-совместимых API (OpenRouter, OpenAI и др.).

    Поддерживает векторизацию документов и запросов через стандартный OpenAI Embeddings API.
    """

    def __init__(
        self,
        api_key: str,
        model: str = "text-embedding-3-small",
        base_url: str = "https://api.openai.com/v1",
        proxies: Optional[dict[str, str]] = None,
        timeout: int = 60,
        max_retries: int = 3,
        vector_size: Optional[int] = None,
        tracer: Optional[Tracer] = None,
    ):
        """
        Инициализация OpenAI-совместимых эмбеддингов.

        :param api_key: API ключ для доступа к сервису
        :param model: Имя модели эмбеддингов для использования
        :param base_url: Базовый URL API (по умолчанию OpenAI)
        :param proxies: Прокси для HTTP запросов (опционально)
        :param timeout: Таймаут запросов в секундах
        :param max_retries: Максимальное количество повторных попыток при ошибках
        :param vector_size: Размерность вектора (опционально, будет определена автоматически)
        :param tracer: Tracer для трассировки (опционально)
        """
        if not api_key:
            raise ValueError("API key cannot be empty")

        if not model:
            raise ValueError("Model name cannot be empty")

        self.api_key = api_key
        self.model = model
        self.base_url = base_url.rstrip("/")
        self.endpoint = f"{self.base_url}/embeddings"
        self.proxies = proxies or {}
        self.timeout = timeout
        self.max_retries = max_retries
        self._vector_size = vector_size
        self.tracer = tracer
        logger.info(
            f"Initialized OpenAICompatibleEmbeddings with model={model}, base_url={self.base_url}"
        )

    def _headers(self) -> dict[str, str]:
        """
        Возвращает заголовки для HTTP запросов.

        :returns: Словарь с заголовками авторизации и типа контента
        """
        return {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
        }

    def _make_request(self, payload: dict[str, Any]) -> requests.Response:
        """
        Выполняет HTTP запрос к API с обработкой ошибок и retry логикой.

        :param payload: Данные для отправки
        :returns: Response объект
        :raises RequestException: При ошибках запроса
        """
        last_exception = None

        for attempt in range(1, self.max_retries + 1):
            try:
                logger.debug(
                    f"Making embeddings request (attempt {attempt}/{self.max_retries}): "
                    f"model={payload.get('model')}, input_count={len(payload.get('input', []))}"
                )

                response = requests.post(
                    self.endpoint,
                    json=payload,
                    headers=self._headers(),
                    proxies=self.proxies if self.proxies else None,
                    timeout=self.timeout,
                )

                response.raise_for_status()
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

    def embed_documents(self, texts: list[str]) -> list[list[float]]:
        if not texts:
            raise ValueError("Texts list cannot be empty")

        if not all(isinstance(text, str) and text.strip() for text in texts):
            raise ValueError("All texts must be non-empty strings")

        trace = self.tracer.get_current_trace() if self.tracer else DummyTrace("no-tracer")

        payload = {
            "model": self.model,
            "input": texts,
        }

        logger.debug(f"Embedding {len(texts)} documents")

        with trace.start_span(
            name="embeddings.embed_documents",
            as_type="embedding",
            input=texts,
            model=self.model,
            metadata={
                "input": texts,
                "documents_count": len(texts),
                "total_text_length": sum(len(text) for text in texts),
            },
        ) as span:
            try:
                response = self._make_request(payload)
                data = response.json()

                if "data" not in data:
                    raise ValueError("Invalid API response: missing 'data' field")

                embeddings = [item["embedding"] for item in data["data"]]

                # Определяем размерность вектора при первом запросе, если не указана
                if self._vector_size is None and embeddings:
                    self._vector_size = len(embeddings[0])
                    logger.info(f"Detected vector size: {self._vector_size}")

                if len(embeddings) != len(texts):
                    raise ValueError(
                        f"Number of embeddings ({len(embeddings)}) "
                        f"does not match number of texts ({len(texts)})"
                    )

                if "usage" in data:
                    span.set_attribute("usage_details", data["usage"])

                span.set_attributes(
                    {
                        "embeddings_count": len(embeddings),
                        "vector_size": len(embeddings[0]) if embeddings else None,
                        "output": embeddings,
                    }
                )

                logger.info(
                    f"Successfully embedded {len(embeddings)} documents. Response: {data["usage"]}"
                )
                return embeddings

            except RequestException as e:
                span.set_attribute("error_type", type(e).__name__)
                logger.error(f"Failed to embed documents: {e}")
                raise
            except (KeyError, ValueError) as e:
                span.set_attribute("error_type", type(e).__name__)
                logger.error(f"Invalid response format: {e}")
                raise

    def embed_query(self, text: str) -> list[float]:
        if not text or not text.strip():
            raise ValueError("Text cannot be empty")

        embeddings = self.embed_documents([text])
        return embeddings[0]

    def get_model_name(self) -> str:
        return self.model

    def get_vector_size(self) -> int:
        if self._vector_size is None:
            logger.debug("Vector size not set, determining from test query")
            test_embedding = self.embed_query("test")
            self._vector_size = len(test_embedding)

        return self._vector_size
