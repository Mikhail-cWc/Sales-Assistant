import logging
from typing import Any, List, Optional

import httpx

from .base import BaseEmbeddings

logger = logging.getLogger(__name__)


class OpenAICompatibleEmbeddings(BaseEmbeddings):

    def __init__(
        self,
        api_key: str,
        model: str = "text-embedding-3-small",
        base_url: str = "https://api.openai.com/v1",
        timeout: int = 60,
        max_retries: int = 3,
        vector_size: Optional[int] = None,
    ):
        """
        Инициализация OpenAI-совместимых эмбеддингов.

        :param api_key: API ключ для доступа к сервису
        :param model: Имя модели эмбеддингов для использования
        :param base_url: Базовый URL API (по умолчанию OpenAI)
        :param timeout: Таймаут запросов в секундах
        :param max_retries: Максимальное количество повторных попыток при ошибках
        :param vector_size: Размерность вектора (опционально, будет определена автоматически)
        """
        if not api_key:
            raise ValueError("API key cannot be empty")

        if not model:
            raise ValueError("Model name cannot be empty")

        self.api_key = api_key
        self.model = model
        self.base_url = base_url.rstrip("/")
        self.endpoint = f"{self.base_url}/embeddings"
        self.timeout = timeout
        self.max_retries = max_retries
        self._vector_size = vector_size

        self._client: Optional[httpx.AsyncClient] = None

        logger.info(
            f"Initialized OpenAICompatibleEmbeddings with model={model}, base_url={self.base_url}"
        )

    def _headers(self) -> dict[str, str]:
        return {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
        }

    def _get_client(self) -> httpx.AsyncClient:
        if self._client is None:
            self._client = httpx.AsyncClient(
                timeout=self.timeout,
                limits=httpx.Limits(max_keepalive_connections=20, max_connections=100),
            )
        return self._client

    async def _make_request(self, payload: dict[str, Any]) -> httpx.Response:
        last_exception = None
        client = self._get_client()

        for attempt in range(1, self.max_retries + 1):
            try:
                logger.debug(
                    f"Making embeddings request (attempt {attempt}/{self.max_retries}): "
                    f"model={payload.get('model')}, input_count={len(payload.get('input', []))}"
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

    async def embed_documents(self, texts: List[str]) -> List[List[float]]:
        if not texts:
            raise ValueError("Texts list cannot be empty")

        if not all(isinstance(text, str) and text.strip() for text in texts):
            raise ValueError("All texts must be non-empty strings")

        payload = {
            "model": self.model,
            "input": texts,
        }

        logger.debug(f"Embedding {len(texts)} documents")

        try:
            response = await self._make_request(payload)
            data = response.json()

            if "data" not in data:
                raise ValueError("Invalid API response: missing 'data' field")

            embeddings = [item["embedding"] for item in data["data"]]

            if self._vector_size is None and embeddings:
                self._vector_size = len(embeddings[0])
                logger.info(f"Detected vector size: {self._vector_size}")

            if len(embeddings) != len(texts):
                raise ValueError(
                    f"Number of embeddings ({len(embeddings)}) "
                    f"does not match number of texts ({len(texts)})"
                )

            logger.info(
                f"Successfully embedded {len(embeddings)} documents. Response: {data.get('usage', {})}"
            )
            return embeddings

        except httpx.HTTPError as e:
            logger.error(f"Failed to embed documents: {e}")
            raise
        except (KeyError, ValueError) as e:
            logger.error(f"Invalid response format: {e}")
            raise

    async def embed_query(self, text: str) -> List[float]:
        if not text or not text.strip():
            raise ValueError("Text cannot be empty")

        try:
            embeddings = await self.embed_documents([text])
            return embeddings[0]
        except Exception as e:
            logger.error(f"Failed to embed query: {e}")
            raise

    async def __aenter__(self):
        return self

    async def __aexit__(self, exc_type, exc_val, exc_tb):
        if self._client:
            await self._client.aclose()
            self._client = None

    def get_model_name(self) -> str:
        return self.model

    async def get_vector_size(self) -> int:
        if self._vector_size is None:
            logger.debug("Vector size not set, determining from test query")
            test_embedding = await self.embed_query("test")
            self._vector_size = len(test_embedding)

        return self._vector_size
