import logging
import re
import time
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

from ..agent.security import SecurityGuard
from ..integrations.wb import bind_wb_user_context, build_wb_user_context
from ..models.message import MessageRole
from .converters import build_source_reference, proto_to_message, tool_name_to_proto

logger = logging.getLogger(__name__)

SOURCE_URL_PATTERN = re.compile(r"URL:\s*(https?://\S+)")


class AgentServiceServicer(agent_service_pb2_grpc.AgentServiceServicer):

    def __init__(
        self,
        agent,
        langfuse_handler: Optional[LangfuseCallbackHandler] = None,
        wb_api_token: str = "",
        security_guard: Optional[SecurityGuard] = None,
    ):
        self.agent = agent
        self.langfuse_handler = langfuse_handler
        self._wb_api_token = wb_api_token
        self._security_guard = security_guard
        logger.info("AgentServiceServicer initialized with LangGraph agent")

    async def _stream_agent_events(
        self,
        messages: list,
        config: dict,
    ) -> AsyncIterator[agent_pb2.StreamEvent]:
        sources = []
        full_content = []
        tool_call_count = 0
        start_time = time.monotonic()

        logger.info("Calling astream_events, messages count=%d", len(messages))
        try:
            async for event in self.agent.astream_events(
                {"messages": messages}, config=config, version="v2"
            ):
                event_name = event["event"]
                if event_name == "on_chat_model_stream":
                    chunk = event["data"]["chunk"]
                    if isinstance(chunk, AIMessageChunk):
                        # reasoning_content (OpenRouter: DeepSeek R1, MiniMax M2, etc.)
                        reasoning = chunk.additional_kwargs.get("reasoning_content", "")
                        if reasoning:
                            yield agent_pb2.StreamEvent(
                                thinking=agent_pb2.ThinkingChunkEvent(content=reasoning)
                            )

                        if isinstance(chunk.content, str) and chunk.content:
                            full_content.append(chunk.content)
                            yield agent_pb2.StreamEvent(
                                text_chunk=agent_pb2.TextChunkEvent(content=chunk.content)
                            )
                        elif isinstance(chunk.content, list):
                            for block in chunk.content:
                                # Anthropic extended thinking format
                                if block.get("type") == "thinking":
                                    yield agent_pb2.StreamEvent(
                                        thinking=agent_pb2.ThinkingChunkEvent(
                                            content=block.get("thinking", "")
                                        )
                                    )
                                elif block.get("type") == "text":
                                    text = block.get("text", "")
                                    if text:
                                        full_content.append(text)
                                        yield agent_pb2.StreamEvent(
                                            text_chunk=agent_pb2.TextChunkEvent(content=text)
                                        )
                elif event_name == "on_tool_start":
                    tool_call_count += 1
                    call_id = str(event.get("run_id", ""))
                    tool_str = event.get("name", "")
                    yield agent_pb2.StreamEvent(
                        tool_start=agent_pb2.ToolStartEvent(
                            call_id=call_id,
                            tool_name=tool_name_to_proto(tool_str),
                        )
                    )

                elif event_name == "on_tool_end":
                    call_id = str(event.get("run_id", ""))
                    tool_str = event.get("name", "")
                    tool_output = event["data"].get("output", "")
                    if isinstance(tool_output, str):
                        for url in SOURCE_URL_PATTERN.findall(tool_output):
                            sources.append(build_source_reference(url, tool_str))
                    yield agent_pb2.StreamEvent(
                        tool_end=agent_pb2.ToolEndEvent(
                            call_id=call_id,
                            tool_name=tool_name_to_proto(tool_str),
                            success=True,
                        )
                    )

        except Exception as exc:
            logger.error("Agent stream error", exc_info=True)
            yield agent_pb2.StreamEvent(
                error=agent_pb2.ErrorEvent(code="INTERNAL", message=str(exc))
            )
            return

        yield agent_pb2.StreamEvent(
            completion=agent_pb2.CompletionEvent(
                full_text="".join(full_content),
                metadata=agent_pb2.AgentMetadata(
                    sources=sources,
                    total_tool_calls=tool_call_count,
                    latency_ms=int((time.monotonic() - start_time) * 1000),
                ),
            )
        )


    async def GenerateAnswer(
        self,
        request: agent_service_pb2.GenerateAnswerRequest,
        context: grpc.aio.ServicerContext,
    ) -> AsyncIterator[agent_service_pb2.GenerateAnswerResponse]:
        """
        Генерирует ответ через LLM-агента со стримингом.

        :param request: gRPC запрос с query, context и top_k
        :param context: gRPC async контекст
        :yields: Стриминг ответы (StreamEvent)
        """
        try:
            logger.info(
                f"Received GenerateAnswer request: query='{request.query[:50]}...', "
                f"context_size={len(request.context)}"
            )

            if self._security_guard is not None:
                sec = self._security_guard.check_input(request.query)
                if sec.action == "block":
                    logger.warning(
                        "SecurityGuard: input blocked [layer=%s reason=%s]",
                        sec.layer,
                        sec.reason,
                    )
                    yield agent_service_pb2.GenerateAnswerResponse(
                        event=agent_pb2.StreamEvent(
                            error=agent_pb2.ErrorEvent(
                                code="SECURITY_BLOCKED",
                                message="Извините, я не могу ответить на этот вопрос.",
                            )
                        )
                    )
                    return

            config = self._build_run_config(request)
            logger.info("Building agent messages...")
            messages = await self._build_agent_messages(request)
            logger.info("Messages built, count=%d", len(messages))
            wb_user_context = (
                build_wb_user_context(
                    user_id=request.user_id,
                    session_id=request.session_id,
                    api_token=self._wb_api_token,
                )
                if request.user_id
                else None
            )

            if wb_user_context is None:
                async for stream_event in self._stream_agent_events(messages, config):
                    yield agent_service_pb2.GenerateAnswerResponse(event=stream_event)
            else:
                with bind_wb_user_context(wb_user_context):
                    async for stream_event in self._stream_agent_events(messages, config):
                        yield agent_service_pb2.GenerateAnswerResponse(event=stream_event)

            logger.info("Completed GenerateAnswer")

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
