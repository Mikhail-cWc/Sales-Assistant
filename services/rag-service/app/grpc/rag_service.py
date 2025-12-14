import logging
from contextlib import contextmanager
from typing import AsyncIterator, Optional

import grpc
import grpc.aio
from langfuse import propagate_attributes

from api.gen.py.assistant.v1.rag import rag_service_pb2, rag_service_pb2_grpc

from ..rag.pipeline import RAGPipeline
from ..tracing import get_global_tracer
from .converters import proto_to_rag_request, rag_response_to_proto

logger = logging.getLogger(__name__)
# Logger для подавления ошибок OpenTelemetry context при закрытии async генераторов
_otel_context_logger = logging.getLogger("opentelemetry.context")


@contextmanager
def safe_propagate_attributes(user_id: Optional[str] = None, session_id: Optional[str] = None):
    """
    Безопасный контекстный менеджер для propagate_attributes.

    Подавляет ошибки OpenTelemetry context, которые возникают при закрытии
    async генераторов в concurrent контекстах. Это не влияет на функциональность.

    :param user_id: ID пользователя для propagation
    :param session_id: ID сессии для propagation
    """
    ctx = propagate_attributes(user_id=user_id, session_id=session_id)
    try:
        yield ctx.__enter__()
    finally:
        # Временно подавляем логирование ошибок OpenTelemetry context
        # при попытке детача контекста из другого async контекста
        original_level = _otel_context_logger.level
        original_disabled = _otel_context_logger.disabled
        _otel_context_logger.setLevel(logging.CRITICAL)
        _otel_context_logger.disabled = True
        try:
            ctx.__exit__(None, None, None)
        except ValueError:
            # Игнорируем ошибку "was created in a different Context"
            # Это происходит при закрытии async генератора в concurrent контексте
            # и не влияет на функциональность
            pass
        finally:
            _otel_context_logger.disabled = original_disabled
            _otel_context_logger.setLevel(original_level)


class RAGServiceServicer(rag_service_pb2_grpc.RAGServiceServicer):
    """
    Реализация gRPC сервиса для RAG.

    Обрабатывает запросы GenerateAnswer и возвращает стриминг ответы асинхронно.
    """

    def __init__(self, rag_pipeline: RAGPipeline):
        self.rag_pipeline = rag_pipeline
        logger.info("RAGServiceServicer initialized")

    async def GenerateAnswer(
        self,
        request: rag_service_pb2.GenerateAnswerRequest,
        context: grpc.aio.ServicerContext,
    ) -> AsyncIterator[rag_service_pb2.GenerateAnswerResponse]:
        """
        Генерирует ответ на запрос пользователя со стримингом.

        :param request: gRPC запрос с query, context и top_k
        :param context: gRPC async контекст для управления запросом
        :yields: Стриминг ответы (chunks, complete_answer, metadata)
        """
        try:
            log_msg = (
                f"Received GenerateAnswer request: query='{request.query[:50]}...', "
                f"top_k={request.top_k}, context_size={len(request.context)}, user_id={request.user_id}, session_id={request.session_id}"
            )
            logger.info(log_msg)

            with safe_propagate_attributes(
                user_id=request.user_id if request.user_id else None,
                session_id=request.session_id if request.session_id else None,
            ):
                tracer = get_global_tracer()
                if tracer:
                    rag_request = proto_to_rag_request(request)

                    trace_metadata = {
                        "grpc_method": "/assistant.v1.rag.RAGService/GenerateAnswer",
                        "top_k": request.top_k,
                        "context_size": len(request.context),
                        "session_history_count": len(rag_request.context),
                    }

                    history_data = []
                    for msg in rag_request.context:
                        history_data.append(
                            {
                                "role": msg.role.value,
                                "content": msg.content,
                                "message_id": msg.message_id,
                                "dialog_id": msg.dialog_id,
                                "created_at": (
                                    msg.created_at.isoformat() if msg.created_at else None
                                ),
                            }
                        )
                    trace_metadata["session_history"] = history_data

                    with tracer.start_trace(
                        name="grpc./assistant.v1.rag.RAGService/GenerateAnswer",
                        input=request.query,
                        user_id=request.user_id if request.user_id else None,
                        session_id=request.session_id if request.session_id else None,
                        metadata=trace_metadata,
                    ) as trace:
                        async for response in self._process_request_async(request, context, trace):
                            yield response
                else:
                    async for response in self._process_request_async(request, context, None):
                        yield response

        except Exception as e:
            logger.error(f"Error in async GenerateAnswer: {e}", exc_info=True)
            context.set_code(grpc.StatusCode.INTERNAL)
            context.set_details(f"Internal server error: {str(e)}")
            raise

    async def _process_request_async(
        self,
        request: rag_service_pb2.GenerateAnswerRequest,
        context: grpc.aio.ServicerContext,
        trace: Optional[object] = None,
    ) -> AsyncIterator[rag_service_pb2.GenerateAnswerResponse]:
        """
        Обрабатывает запрос и генерирует ответы.

        :param request: gRPC запрос
        :param context: gRPC async контекст
        :param trace: Trace объект для трейсинга (опционально)
        :yields: Стриминг ответы
        """
        rag_request = proto_to_rag_request(request)

        if trace:
            trace.set_attribute("input", request.query)

        stream_generator, final_response = await self.rag_pipeline.generate_answer_stream(
            rag_request
        )

        full_content = []
        chunk_count = 0

        async for chunk in stream_generator:
            full_content.append(chunk)
            chunk_count += 1
            response = rag_service_pb2.GenerateAnswerResponse()
            response.chunk = chunk
            yield response

        complete_content = "".join(full_content)
        final_response.content = complete_content

        self.rag_pipeline._save_to_cache(rag_request.query, complete_content)

        complete_response = rag_service_pb2.GenerateAnswerResponse()
        complete_response.complete_answer = complete_content
        yield complete_response

        metadata_response = rag_response_to_proto(final_response)
        yield metadata_response

        if trace:
            trace.set_attribute("output", complete_content)
            trace.set_attribute("chunk_count", chunk_count)
            trace.set_attribute("response_length", len(complete_content))
            trace.set_attribute("sources_count", len(final_response.sources))
            trace.set_status("success")

            logger.info(
                f"Completed GenerateAnswer: content_length={len(complete_content)}, "
                f"sources_count={len(final_response.sources)}"
            )
