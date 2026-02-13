import logging
import re
from typing import AsyncIterator, Optional

import grpc
import grpc.aio
from langchain_core.messages import AIMessageChunk, HumanMessage, AIMessage
from langfuse.callback import CallbackHandler as LangfuseCallbackHandler

from api.gen.py.assistant.v1.rag import rag_pb2, rag_service_pb2, rag_service_pb2_grpc

from ..models.message import MessageRole
from .converters import proto_to_message

logger = logging.getLogger(__name__)

SOURCE_URL_PATTERN = re.compile(r"URL:\s*(https?://\S+)")


class RAGServiceServicer(rag_service_pb2_grpc.RAGServiceServicer):
    """Реализация gRPC сервиса с LLM-агентом."""

    def __init__(self, agent, langfuse_handler: Optional[LangfuseCallbackHandler] = None):
        self.agent = agent
        self.langfuse_handler = langfuse_handler
        logger.info("RAGServiceServicer initialized with LangGraph agent")

    async def GenerateAnswer(
        self,
        request: rag_service_pb2.GenerateAnswerRequest,
        context: grpc.aio.ServicerContext,
    ) -> AsyncIterator[rag_service_pb2.GenerateAnswerResponse]:
        """
        Генерирует ответ через LLM-агента со стримингом.

        :param request: gRPC запрос с query, context и top_k
        :param context: gRPC async контекст
        :yields: Стриминг ответы (chunks, complete_answer, metadata)
        """
        try:
            logger.info(
                f"Received GenerateAnswer request: query='{request.query[:50]}...', "
                f"context_size={len(request.context)}"
            )

            messages = self._build_messages(request)

            config = {}
            if self.langfuse_handler:
                config["callbacks"] = [self.langfuse_handler.create_handler(
                    user_id=request.user_id if request.user_id else None,
                    session_id=request.session_id if request.session_id else None,
                    metadata={
                        "grpc_method": "/assistant.v1.rag.RAGService/GenerateAnswer",
                        "context_size": len(request.context),
                    },
                )]

            full_content = []
            source_urls = []

            async for event in self.agent.astream_events(
                {"messages": messages}, config=config, version="v2"
            ):
                if event["event"] == "on_chat_model_stream":
                    chunk = event["data"]["chunk"]
                    if isinstance(chunk, AIMessageChunk) and chunk.content:
                        full_content.append(chunk.content)
                        response = rag_service_pb2.GenerateAnswerResponse()
                        response.chunk = chunk.content
                        yield response

                elif event["event"] == "on_tool_end":
                    tool_output = event["data"].get("output", "")
                    if isinstance(tool_output, str):
                        urls = SOURCE_URL_PATTERN.findall(tool_output)
                        source_urls.extend(urls)

            complete_content = "".join(full_content)

            complete_response = rag_service_pb2.GenerateAnswerResponse()
            complete_response.complete_answer = complete_content
            yield complete_response

            metadata = rag_pb2.RAGMetadata(source_urls=list(dict.fromkeys(source_urls)))
            metadata_response = rag_service_pb2.GenerateAnswerResponse()
            metadata_response.metadata.CopyFrom(metadata)
            yield metadata_response

            logger.info(
                f"Completed GenerateAnswer: content_length={len(complete_content)}, "
                f"sources_count={len(source_urls)}"
            )

        except Exception as e:
            logger.error(f"Error in GenerateAnswer: {e}", exc_info=True)
            context.set_code(grpc.StatusCode.INTERNAL)
            context.set_details(f"Internal server error: {str(e)}")
            raise

    def _build_messages(self, request):
        messages = []
        for proto_msg in request.context:
            msg = proto_to_message(proto_msg)
            if msg.role == MessageRole.USER:
                messages.append(HumanMessage(content=msg.content))
            elif msg.role == MessageRole.ASSISTANT:
                messages.append(AIMessage(content=msg.content))

        messages.append(HumanMessage(content=request.query))
        return messages
