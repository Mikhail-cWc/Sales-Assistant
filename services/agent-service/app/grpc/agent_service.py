import logging
import re
from typing import Any, AsyncIterator, Optional

import grpc
import grpc.aio
from langchain_core.messages import AIMessage, AIMessageChunk, HumanMessage
from langfuse.langchain import CallbackHandler as LangfuseCallbackHandler

from api.gen.py.assistant.v1.agent import (
    agent_pb2,
    agent_service_pb2,
    agent_service_pb2_grpc,
)

from ..integrations.wb import bind_wb_user_context, build_wb_user_context
from ..models.message import MessageRole
from .converters import proto_to_message

logger = logging.getLogger(__name__)

SOURCE_URL_PATTERN = re.compile(r"URL:\s*(https?://\S+)")


class AgentServiceServicer(agent_service_pb2_grpc.AgentServiceServicer):

    def __init__(
        self,
        agent,
        langfuse_handler: Optional[LangfuseCallbackHandler] = None,
        wb_api_token: str = "",
    ):
        self.agent = agent
        self.langfuse_handler = langfuse_handler
        self._wb_api_token = wb_api_token
        logger.info("AgentServiceServicer initialized with LangGraph agent")

    async def GenerateAnswer(
        self,
        request: agent_service_pb2.GenerateAnswerRequest,
        context: grpc.aio.ServicerContext,
    ) -> AsyncIterator[agent_service_pb2.GenerateAnswerResponse]:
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

            config = self._build_run_config(request)
            messages = await self._build_agent_messages(request)
            wb_user_context = (
                build_wb_user_context(
                    user_id=request.user_id,
                    session_id=request.session_id,
                    api_token=self._wb_api_token,
                )
                if request.user_id
                else None
            )

            full_content = []
            source_urls = []

            if wb_user_context is None:
                async for event in self.agent.astream_events(
                    {"messages": messages}, config=config, version="v2"
                ):
                    if event["event"] == "on_chat_model_stream":
                        chunk = event["data"]["chunk"]
                        if isinstance(chunk, AIMessageChunk) and chunk.content:
                            full_content.append(chunk.content)
                            response = agent_service_pb2.GenerateAnswerResponse()
                            response.chunk = chunk.content
                            yield response
                    elif event["event"] == "on_tool_end":
                        tool_output = event["data"].get("output", "")
                        if isinstance(tool_output, str):
                            urls = SOURCE_URL_PATTERN.findall(tool_output)
                            source_urls.extend(urls)
            else:
                with bind_wb_user_context(wb_user_context):
                    async for event in self.agent.astream_events(
                        {"messages": messages}, config=config, version="v2"
                    ):
                        if event["event"] == "on_chat_model_stream":
                            chunk = event["data"]["chunk"]
                            if isinstance(chunk, AIMessageChunk) and chunk.content:
                                full_content.append(chunk.content)
                                response = agent_service_pb2.GenerateAnswerResponse()
                                response.chunk = chunk.content
                                yield response
                        elif event["event"] == "on_tool_end":
                            tool_output = event["data"].get("output", "")
                            if isinstance(tool_output, str):
                                urls = SOURCE_URL_PATTERN.findall(tool_output)
                                source_urls.extend(urls)

            complete_content = "".join(full_content)

            complete_response = agent_service_pb2.GenerateAnswerResponse()
            complete_response.complete_answer = complete_content
            yield complete_response

            metadata = agent_pb2.AgentMetadata(source_urls=list(dict.fromkeys(source_urls)))
            metadata_response = agent_service_pb2.GenerateAnswerResponse()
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

    async def _build_agent_messages(self, request) -> list:
        session_id = request.session_id.strip()
        include_context = not await self._has_thread_checkpoint(session_id)
        return self._build_messages(request, include_context=include_context)

    def _build_run_config(self, request) -> dict[str, Any]:
        config: dict[str, Any] = {}
        session_id = request.session_id.strip()
        if session_id:
            config["configurable"] = {"thread_id": session_id}
        if self.langfuse_handler:
            config["callbacks"] = [self.langfuse_handler]
            config["metadata"] = {
                "langfuse_user_id": request.user_id if request.user_id else None,
                "langfuse_session_id": request.session_id if request.session_id else None,
                "grpc_method": "/assistant.v1.agent.AgentService/GenerateAnswer",
                "context_size": str(len(request.context)),
            }
        return config

    async def _has_thread_checkpoint(self, session_id: str) -> bool:
        if not session_id or not hasattr(self.agent, "aget_state"):
            return False
        try:
            snapshot = await self.agent.aget_state({"configurable": {"thread_id": session_id}})
        except Exception:
            logger.warning(
                "Failed to inspect LangGraph state for session_id=%s", session_id, exc_info=True
            )
            return False
        created_at = getattr(snapshot, "created_at", None)
        values = getattr(snapshot, "values", {})
        return created_at is not None or bool(values)

    def _build_messages(self, request, *, include_context: bool = True):
        messages = []
        if include_context:
            for proto_msg in request.context:
                msg = proto_to_message(proto_msg)
                if msg.role == MessageRole.USER:
                    messages.append(HumanMessage(content=msg.content))
                elif msg.role == MessageRole.ASSISTANT:
                    messages.append(AIMessage(content=msg.content))

        messages.append(HumanMessage(content=request.query))
        return messages
