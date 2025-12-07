import logging
import time
from contextlib import contextmanager
from typing import Generator, Optional, Tuple

from langchain_core.embeddings import Embeddings

from ..llm.base import BaseLLM
from ..models.llm import GenerationConfig
from ..models.rag import RAGRequest, RAGResponse
from ..tracing import get_current_span, get_current_trace
from ..vectore_store.base import VectorStoreManager
from .prompts import build_rag_prompt
from .retriever import DocumentRetriever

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
        embeddings: Embeddings,
        default_top_k: int = 5,
        cache_enabled: bool = False,
        cache_threshold: float = 0.85,
    ):
        """
        Инициализация RAG пайплайна.

        :param llm: LLM для генерации ответов
        :param vector_store: Менеджер векторного хранилища
        :param embeddings: Объект Embeddings для создания эмбеддингов
        :param default_top_k: Количество документов для поиска по умолчанию
        :param cache_enabled: Включен ли кэш (TODO: реализовать для будущей поддержки)
        :param cache_threshold: Порог схожести для кэша (TODO: реализовать для будущей поддержки)
        """
        self.llm = llm
        self.vector_store = vector_store
        self.embeddings = embeddings
        self.default_top_k = default_top_k
        self.cache_enabled = cache_enabled
        self.cache_threshold = cache_threshold

        self.retriever = DocumentRetriever(
            vector_store=vector_store,
            embeddings=embeddings,
            default_top_k=default_top_k,
        )

        logger.info(
            f"Initialized RAGPipeline with default_top_k={default_top_k}, "
            f"cache_enabled={cache_enabled}"
        )

    def _check_cache(self, query: str, user_id: str = "", session_id: str = "") -> Optional[str]:
        """
        Проверяет кэш на наличие похожего запроса.

        TODO: реализовать проверку кэша.

        :param query: Поисковый запрос
        :param user_id: Идентификатор пользователя
        :param session_id: Идентификатор сессии
        :returns: Ответ из кэша или None
        """
        if not self.cache_enabled:
            return None

        trace = get_current_trace()

        metadata = {"query": query[:200]}
        if user_id:
            metadata["user_id"] = user_id
        if session_id:
            metadata["session_id"] = session_id

        with trace.start_span(
            name="rag.cache_check",
            as_type="span",
            input=query[:200],
            metadata=metadata,
        ) as span:
            try:
                # TODO: Реализовать проверку кэша
                # cache_entry = self.vector_store.search_cache(
                #     embeddings=self.embeddings,
                #     query=query,
                #     k=1,
                #     score_threshold=self.cache_threshold
                # )
                # if cache_entry:
                #     logger.info(f"Cache hit for query: {query[:50]}...")
                #     span.set_attributes({
                #         "cache_hit": True,
                #         "cache_score": cache_entry.score,
                #     })
                #     return cache_entry.response
                span.set_attribute("cache_hit", False)
                return None
            except Exception as e:
                span.set_attribute("error_type", type(e).__name__)
                logger.error(f"Cache check failed: {e}")
                raise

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
        # self.vector_store.add_to_cache(
        #     embeddings=self.embeddings,
        #     query_text=query,
        #     response=response
        # )
        # logger.debug(f"Cached response for query: {query[:50]}...")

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
        user_id = request.user_id
        session_id = request.session_id

        trace = get_current_trace()

        # Проверка кэша (TODO: реализовать для будущей поддержки)
        cached_response = self._check_cache(query, user_id, session_id)
        if cached_response:
            return RAGResponse(content=cached_response, sources=[])

        documents = self.retriever.retrieve(query, top_k=top_k)

        # История сессии для промпта и трейсинга
        session_history = request.context if request.context else []
        history_count = len(session_history)

        prompt = build_rag_prompt(
            query=query,
            documents=documents,
            messages=session_history if session_history else None,
        )

        logger.debug(f"Generating answer with LLM: {self.llm.get_model_name()}")

        try:
            generation_metadata = {
                "prompt_length": len(prompt),
                "documents_count": len(documents),
                "session_history_count": history_count,
            }

            # Добавляем краткую информацию о истории в трейсинг
            if session_history:
                history_summary = []
                for msg in session_history[-5:]:  # Последние 5 сообщений для краткости
                    role_short = msg.role.value[:1].upper()
                    content_preview = (
                        msg.content[:50] + "..." if len(msg.content) > 50 else msg.content
                    )
                    history_summary.append(f"{role_short}: {content_preview}")
                generation_metadata["session_history_preview"] = " | ".join(history_summary)

            with trace.start_span(
                name="rag.generation",
                as_type="generation",
                input=prompt[:200],
                model=self.llm.get_model_name(),
                metadata=generation_metadata,
            ) as span:
                llm_response = self.llm.generate(prompt, config=config)

                source_urls = DocumentRetriever.extract_source_urls(documents)

                span_attributes = {
                    "output": llm_response.content,
                    "response_length": len(llm_response.content),
                    "documents_count": len(documents),
                    "sources_count": len(source_urls),
                    "finish_reason": llm_response.finish_reason,
                }

                if llm_response.usage:
                    span_attributes["usage_details"] = llm_response.usage

                span.set_attributes(span_attributes)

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
        except Exception as e:
            span = get_current_span()
            if span:
                span.set_attribute("error_type", type(e).__name__)
            logger.error(f"Failed to generate answer: {e}")
            raise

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
        user_id = request.user_id
        session_id = request.session_id

        trace = get_current_trace()

        # Проверка кэша (TODO: реализовать для будущей поддержки)
        cached_response = self._check_cache(query, user_id, session_id)
        if cached_response:
            # Если есть кэш, стримим его по частям
            def cached_stream():
                chunk_size = 100
                for i in range(0, len(cached_response), chunk_size):
                    yield cached_response[i : i + chunk_size]

            return cached_stream(), RAGResponse(content=cached_response, sources=[])

        documents = self.retriever.retrieve(query, top_k=top_k)

        source_urls = DocumentRetriever.extract_source_urls(documents)

        session_history = request.context if request.context else []
        history_count = len(session_history)

        prompt = build_rag_prompt(
            query=query,
            documents=documents,
            messages=session_history if session_history else None,
        )

        logger.debug(f"Streaming answer with LLM: {self.llm.get_model_name()}")

        full_content = []
        chunk_count = 0
        start_time = time.time()
        first_token_time = None

        generation_metadata = {
            "prompt_length": len(prompt),
            "documents_count": len(documents),
            "streaming": True,
            "session_history_count": history_count,
        }

        span_context = trace.start_span(
            name="rag.generation",
            as_type="generation",
            input=prompt,
            model=self.llm.get_model_name(),
            metadata=generation_metadata,
        )
        span = span_context.__enter__()

        def stream_generator():
            nonlocal full_content, chunk_count, first_token_time
            try:
                for chunk in self.llm.generate_stream(prompt, config=config):
                    if chunk_count == 0 and first_token_time is None:
                        first_token_time = time.time()
                        ttft_ms = (first_token_time - start_time) * 1000
                        span.set_attribute("time_to_first_token_ms", ttft_ms)
                        logger.debug(f"Time to first token: {ttft_ms:.2f}ms")

                    full_content.append(chunk)
                    chunk_count += 1
                    yield chunk

                complete_content = "".join(full_content)
                total_time_ms = (time.time() - start_time) * 1000

                span.set_attributes(
                    {
                        "output": complete_content,
                        "response_length": len(complete_content),
                        "documents_count": len(documents),
                        "sources_count": len(source_urls),
                        "chunk_count": chunk_count,
                        "total_time_ms": total_time_ms,
                    }
                )

                if first_token_time:
                    generation_time_ms = (time.time() - first_token_time) * 1000
                    span.set_attribute("generation_time_ms", generation_time_ms)

                logger.info(
                    f"Stream completed: {chunk_count} chunks, "
                    f"{len(complete_content)} chars, "
                    f"TTFT: {(first_token_time - start_time) * 1000:.2f}ms"
                )
            except Exception as e:
                span.set_attribute("error_type", type(e).__name__)
                logger.error(f"Failed to stream answer: {e}")
                raise
            finally:
                try:
                    span_context.__exit__(None, None, None)
                except Exception:
                    pass

        generator = stream_generator()
        final_response = RAGResponse(
            content="",
            sources=source_urls,
            metadata={},
        )

        return generator, final_response
