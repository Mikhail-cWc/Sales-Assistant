import logging
from typing import Generator, Optional, Tuple

from langchain_core.documents import Document

from ..llm.base import BaseLLM
from ..models.llm import GenerationConfig
from ..models.rag import RAGRequest, RAGResponse
from ..tracing.tracer import Tracer
from ..vectore_store.base import VectorStoreManager
from .prompts import build_rag_prompt

logger = logging.getLogger(__name__)


class RAGPipeline:
    """
    RAG пайплайн для генерации ответов на основе поиска в векторной БД.

    Объединяет retrieval (поиск документов) и generation (генерация ответа через LLM).
    """

    def __init__(
        self,
        llm: BaseLLM,
        vector_store: VectorStoreManager,
        default_top_k: int = 5,
        cache_enabled: bool = False,
        cache_threshold: float = 0.85,
        tracer: Optional[Tracer] = None,
    ):
        """
        Инициализация RAG пайплайна.

        :param llm: LLM для генерации ответов
        :param vector_store: Менеджер векторного хранилища
        :param default_top_k: Количество документов для поиска по умолчанию
        :param cache_enabled: Включен ли кэш (TODO: реализовать для будущей поддержки)
        :param cache_threshold: Порог схожести для кэша (TODO: реализовать для будущей поддержки)
        :param tracer: Tracer для трассировки (опционально)
        """
        self.llm = llm
        self.vector_store = vector_store
        self.default_top_k = default_top_k
        self.cache_enabled = cache_enabled
        self.cache_threshold = cache_threshold
        self.tracer = tracer

        logger.info(
            f"Initialized RAGPipeline with default_top_k={default_top_k}, "
            f"cache_enabled={cache_enabled}"
        )

    def _check_cache(self, query: str) -> Optional[str]:
        """
        Проверяет кэш на наличие похожего запроса.

        TODO: реализовать проверку кэша.

        :param query: Поисковый запрос
        :returns: Ответ из кэша или None
        """
        if not self.cache_enabled:
            return None

        trace = self.tracer.get_current_trace() if self.tracer else None
        span = None

        if trace:
            span = trace.start_span(
                name="rag.cache_check",
                metadata={"query": query[:200]},
            )

        try:
            # TODO: Реализовать проверку кэша
            # cache_entry = self.vector_store.search_cache(
            #     query, k=1, score_threshold=self.cache_threshold
            # )
            # if cache_entry:
            #     logger.info(f"Cache hit for query: {query[:50]}...")
            #     if span:
            #         span.set_attribute("cache_hit", True)
            #         span.set_attribute("cache_score", cache_entry.score)
            #     return cache_entry.response
            if span:
                span.set_attribute("cache_hit", False)
            return None
        finally:
            if span:
                span.end()

    def _save_to_cache(self, query: str, response: str) -> None:
        """
        Сохраняет запрос и ответ в кэш.

        TODO: реализовать сохранение в кэш.

        :param query: Поисковый запрос
        :param response: Сгенерированный ответ
        """
        if not self.cache_enabled:
            return

        # TODO: Реализовать сохранение в кэш
        # self.vector_store.add_to_cache(query_text=query, response=response)
        # logger.debug(f"Cached response for query: {query[:50]}...")

    def _retrieve_documents(self, query: str, top_k: int) -> list[Document]:
        """
        Ищет релевантные документы в векторной БД.

        :param query: Поисковый запрос
        :param top_k: Количество документов для поиска
        :returns: Список найденных документов
        """
        trace = self.tracer.get_current_trace() if self.tracer else None
        span = None

        if trace:
            span = trace.start_span(
                name="rag.retrieval",
                metadata={
                    "query": query[:200],
                    "top_k": top_k,
                },
            )

        try:
            logger.debug(f"Searching documents for query: {query[:50]}..., top_k={top_k}")
            documents = self.vector_store.search_documents(query, k=top_k)
            logger.info(f"Found {len(documents)} documents")

            if span:
                span.set_attribute("documents_count", len(documents))
                source_urls = self._extract_source_urls(documents)
                span.set_attribute("sources_count", len(source_urls))
                if source_urls:
                    span.set_attribute("sources", source_urls[:10])  # Ограничиваем количество

            return documents
        finally:
            if span:
                span.end()

    def _extract_source_urls(self, documents: list[Document]) -> list[str]:
        """
        Извлекает source_urls из найденных документов.

        :param documents: Список документов
        :returns: Список уникальных source_urls
        """
        source_urls = []
        seen_urls = set()

        for doc in documents:
            source_url = doc.metadata.get("source_url")
            if source_url and source_url not in seen_urls:
                source_urls.append(source_url)
                seen_urls.add(source_url)

        return source_urls

    def generate_answer(
        self,
        request: RAGRequest,
        config: Optional[GenerationConfig] = None,
    ) -> RAGResponse:
        """
        Генерирует ответ на запрос синхронно.

        :param request: RAG запрос
        :param config: Конфигурация генерации LLM
        :returns: RAG ответ
        """
        query = request.query
        top_k = request.top_k if request.top_k > 0 else self.default_top_k

        trace = self.tracer.get_current_trace() if self.tracer else None
        generation_span = None

        # Проверка кэша (TODO: реализовать для будущей поддержки)
        cached_response = self._check_cache(query)
        if cached_response:
            return RAGResponse(content=cached_response, sources=[])

        documents = self._retrieve_documents(query, top_k)

        prompt = build_rag_prompt(
            query=query,
            documents=documents,
            messages=request.context if request.context else None,
        )

        if trace:
            generation_span = trace.start_span(
                name="rag.generation",
                metadata={
                    "model": self.llm.get_model_name(),
                    "prompt_length": len(prompt),
                    "documents_count": len(documents),
                },
            )

        try:
            logger.debug(f"Generating answer with LLM: {self.llm.get_model_name()}")
            llm_response = self.llm.generate(prompt, config=config)

            source_urls = self._extract_source_urls(documents)

            if generation_span:
                generation_span.set_attribute("response_length", len(llm_response.content))
                if llm_response.usage:
                    generation_span.set_attribute(
                        "tokens_prompt", llm_response.usage.get("prompt_tokens")
                    )
                    generation_span.set_attribute(
                        "tokens_completion", llm_response.usage.get("completion_tokens")
                    )
                    generation_span.set_attribute(
                        "tokens_total", llm_response.usage.get("total_tokens")
                    )
                generation_span.set_attribute("finish_reason", llm_response.finish_reason)
                generation_span.set_attribute("sources_count", len(source_urls))

            # Сохранение в кэш (TODO: реализовать для будущей поддержки)
            self._save_to_cache(query, llm_response.content)

            return RAGResponse(
                content=llm_response.content,
                sources=source_urls,
                metadata={
                    "model": llm_response.model,
                    "usage": llm_response.usage,
                    "finish_reason": llm_response.finish_reason,
                },
            )
        finally:
            if generation_span:
                generation_span.end()

    def generate_answer_stream(
        self,
        request: RAGRequest,
        config: Optional[GenerationConfig] = None,
    ) -> Tuple[Generator[str, None, None], RAGResponse]:
        """
        Генерирует ответ на запрос со стримингом.

        Возвращает кортеж: (генератор чанков, финальный RAGResponse).

        :param request: RAG запрос
        :param config: Конфигурация генерации LLM
        :returns: Кортеж (генератор чанков, финальный RAG ответ)
        """
        query = request.query
        top_k = request.top_k if request.top_k > 0 else self.default_top_k

        trace = self.tracer.get_current_trace() if self.tracer else None
        generation_span = None

        # Проверка кэша (TODO: реализовать для будущей поддержки)
        cached_response = self._check_cache(query)
        if cached_response:
            # Если есть кэш, стримим его по частям
            def cached_stream():
                chunk_size = 100
                for i in range(0, len(cached_response), chunk_size):
                    yield cached_response[i : i + chunk_size]

            return cached_stream(), RAGResponse(content=cached_response, sources=[])

        documents = self._retrieve_documents(query, top_k)

        source_urls = self._extract_source_urls(documents)

        prompt = build_rag_prompt(
            query=query,
            documents=documents,
            messages=request.context if request.context else None,
        )

        if trace:
            generation_span = trace.start_span(
                name="rag.generation",
                metadata={
                    "model": self.llm.get_model_name(),
                    "prompt_length": len(prompt),
                    "documents_count": len(documents),
                    "streaming": True,
                },
            )

        logger.debug(f"Streaming answer with LLM: {self.llm.get_model_name()}")
        full_content = []
        chunk_count = 0

        def stream_generator():
            nonlocal full_content, chunk_count
            try:
                for chunk in self.llm.generate_stream(prompt, config=config):
                    full_content.append(chunk)
                    chunk_count += 1
                    yield chunk
            finally:
                # После завершения стрима обновляем span
                if generation_span:
                    complete_content = "".join(full_content)
                    generation_span.set_attribute("response_length", len(complete_content))
                    generation_span.set_attribute("chunk_count", chunk_count)
                    generation_span.set_attribute("sources_count", len(source_urls))
                    generation_span.end()

        generator = stream_generator()
        final_response = RAGResponse(
            content="",
            sources=source_urls,
            metadata={},
        )

        return generator, final_response
