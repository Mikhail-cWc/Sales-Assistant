import logging
from typing import Iterator

import grpc

from api.gen.py.assistant.v1.rag import rag_service_pb2, rag_service_pb2_grpc

from ..rag.pipeline import RAGPipeline
from .converters import proto_to_rag_request, rag_response_to_proto

logger = logging.getLogger(__name__)


class RAGServiceServicer(rag_service_pb2_grpc.RAGServiceServicer):
    """
    Реализация gRPC сервиса для RAG.

    Обрабатывает запросы GenerateAnswer и возвращает стриминг ответы.
    """

    def __init__(self, rag_pipeline: RAGPipeline):
        """
        Инициализация сервиса.

        :param rag_pipeline: RAG пайплайн для генерации ответов
        """
        self.rag_pipeline = rag_pipeline
        logger.info("RAGServiceServicer initialized")

    def GenerateAnswer(
        self,
        request: rag_service_pb2.GenerateAnswerRequest,
        context: grpc.ServicerContext,
    ) -> Iterator[rag_service_pb2.GenerateAnswerResponse]:
        """
        Генерирует ответ на запрос пользователя со стримингом.

        :param request: gRPC запрос с query, context и top_k
        :param context: gRPC контекст для управления запросом
        :yields: Стриминг ответы (chunks, complete_answer, metadata)
        """
        try:
            logger.info(
                f"Received GenerateAnswer request: query='{request.query[:50]}...', "
                f"top_k={request.top_k}, context_size={len(request.context)}"
            )

            rag_request = proto_to_rag_request(request)

            stream_generator, final_response = self.rag_pipeline.generate_answer_stream(rag_request)

            full_content = []
            for chunk in stream_generator:
                full_content.append(chunk)
                response = rag_service_pb2.GenerateAnswerResponse()
                response.chunk = chunk
                yield response

            complete_content = "".join(full_content)
            final_response.content = complete_content

            # Сохраняем в кэш (зарезервировано)
            self.rag_pipeline._save_to_cache(rag_request.query, complete_content)

            complete_response = rag_service_pb2.GenerateAnswerResponse()
            complete_response.complete_answer = complete_content
            yield complete_response

            metadata_response = rag_response_to_proto(final_response)
            yield metadata_response

            logger.info(
                f"Completed GenerateAnswer: content_length={len(complete_content)}, "
                f"sources_count={len(final_response.sources)}"
            )

        except Exception as e:
            logger.error(f"Error in GenerateAnswer: {e}", exc_info=True)
            context.set_code(grpc.StatusCode.INTERNAL)
            context.set_details(f"Internal server error: {str(e)}")
            raise
