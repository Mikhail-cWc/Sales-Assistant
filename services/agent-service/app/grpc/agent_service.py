import asyncio
import logging
import re
import time
from typing import Any, AsyncIterator, Optional

import grpc
import grpc.aio
from langchain_core.messages import AIMessage, AIMessageChunk, HumanMessage, SystemMessage
from langchain_openrouter import ChatOpenRouter
from langfuse import Langfuse
from langfuse.langchain import CallbackHandler as LangfuseCallbackHandler

from api.gen.py.assistant.v1.agent import (
    agent_pb2,
    agent_service_pb2,
    agent_service_pb2_grpc,
)

from ..agent.graph import DEFAULT_BLOCK_MESSAGE, INPUT_BLOCK_MESSAGES, llm_classify_input
from ..agent.security import SecurityGuard
from ..integrations.wb import bind_wb_user_context, build_wb_user_context
from ..models.message import MessageRole
from .converters import proto_to_message, tool_name_to_proto

logger = logging.getLogger(__name__)

SOURCE_URL_PATTERN = re.compile(r"URL:\s*(https?://\S+)")

_WB_ANALYTICS_TOOLS = frozenset({
    "funnel_overview", "funnel_history",
    "search_overview", "search_texts", "search_orders",
    "stock_snapshot", "product_diagnose", "product_events_calendar",
})


class AgentServiceServicer(agent_service_pb2_grpc.AgentServiceServicer):

    def __init__(
        self,
        agent,
        langfuse_handler: Optional[LangfuseCallbackHandler] = None,
        wb_api_token: str = "",
        security_guard: Optional[SecurityGuard] = None,
        classifier_llm: Optional[ChatOpenRouter] = None,
        input_prompt_cfg: Optional[dict] = None,
        langfuse_client: Optional[Langfuse] = None,
    ):
        self.agent = agent
        self.langfuse_handler = langfuse_handler
        self._wb_api_token = wb_api_token
        self._security_guard = security_guard
        self._classifier_llm = classifier_llm
        self._input_prompt_cfg = input_prompt_cfg
        self._langfuse = langfuse_client
        logger.info("AgentServiceServicer initialized with LangGraph agent")

    async def _stream_agent_events(
        self,
        messages: list,
        config: dict,
        *,
        input_check_task: Optional[asyncio.Task] = None,
        analytics_tools_used: Optional[set] = None,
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
                if input_check_task is not None and input_check_task.done():
                    category = input_check_task.result()
                    if category != "in_domain":
                        msg = INPUT_BLOCK_MESSAGES.get(category, DEFAULT_BLOCK_MESSAGE)
                        logger.warning("SecurityGuard [llm_input]: blocked mid-stream — category=%s", category)
                        yield agent_pb2.StreamEvent(
                            error=agent_pb2.ErrorEvent(code="INPUT_BLOCKED", message=msg)
                        )
                        return
                    input_check_task = None

                event_name = event["event"]
                if event_name == "on_chat_model_stream":
                    chunk = event["data"]["chunk"]
                    if isinstance(chunk, AIMessageChunk):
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
                    if analytics_tools_used is not None and tool_str in _WB_ANALYTICS_TOOLS:
                        analytics_tools_used.add(tool_str)
                    tool_output = event["data"].get("output", "")
                    if isinstance(tool_output, str):
                        for url in SOURCE_URL_PATTERN.findall(tool_output):
                            sources.append(url)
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

        if input_check_task is not None:
            category = await input_check_task
            if category != "in_domain":
                msg = INPUT_BLOCK_MESSAGES.get(category, DEFAULT_BLOCK_MESSAGE)
                logger.warning("SecurityGuard [llm_input]: blocked post-stream — category=%s", category)
                yield agent_pb2.StreamEvent(
                    error=agent_pb2.ErrorEvent(code="INPUT_BLOCKED", message=msg)
                )
                return

        yield agent_pb2.StreamEvent(
            completion=agent_pb2.CompletionEvent(
                full_text="".join(full_content),
                metadata=agent_pb2.AgentMetadata(
                    source_urls=sources,
                    total_tool_calls=tool_call_count,
                    latency_ms=int((time.monotonic() - start_time) * 1000),
                ),
            )
        )


    async def _generate_follow_up_suggestions(
        self,
        query: str,
        analytics_tools_used: set,
        *,
        timeout_sec: float = 8.0,
    ) -> list[str]:
        if not self._classifier_llm or not analytics_tools_used:
            return []
        tools_str = ", ".join(sorted(analytics_tools_used))
        system_prompt = (
            "Ты помогаешь продавцу на Wildberries задавать уточняющие вопросы. "
            "Отвечай только списком вопросов — каждый на новой строке, без нумерации и лишних символов."
        )
        user_prompt = (
            f"Пользователь спросил: «{query}»\n"
            f"Агент использовал инструменты: {tools_str}\n\n"
            "Предложи 3 коротких (до 10 слов) следующих вопроса."
        )
        try:
            response = await asyncio.wait_for(
                self._classifier_llm.ainvoke([
                    SystemMessage(content=system_prompt),
                    HumanMessage(content=user_prompt),
                ]),
                timeout=timeout_sec,
            )
            suggestions = [
                line.strip().lstrip("—-•").strip()
                for line in response.content.strip().splitlines()
                if line.strip()
            ]
            return suggestions[:3]
        except Exception:
            logger.exception("Failed to generate follow-up suggestions")
            return []

    async def _traced_classify_input(
        self, query: str, *, user_id: str = "", session_id: str = ""
    ) -> str:
        if not self._langfuse:
            return await llm_classify_input(
                self._classifier_llm, self._input_prompt_cfg, query
            )

        with self._langfuse.start_as_current_observation(
            name="security_input_classify",
            as_type="generation",
            model=getattr(self._classifier_llm, "model_name", None),
            input=query,
            metadata={"user_id": user_id, "session_id": session_id},
        ) as generation:
            try:
                category = await llm_classify_input(
                    self._classifier_llm, self._input_prompt_cfg, query
                )
                generation.update(
                    output=category,
                    metadata={"user_id": user_id, "session_id": session_id, "blocked": category != "in_domain"},
                )
                return category
            except Exception:
                generation.update(
                    output="in_domain",
                    level="ERROR",
                    status_message="classifier error, failing open",
                )
                return "in_domain"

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

            input_check_task = None
            if self._classifier_llm and self._input_prompt_cfg:
                input_check_task = asyncio.create_task(
                    self._traced_classify_input(
                        request.query,
                        user_id=request.user_id,
                        session_id=request.session_id,
                    )
                )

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

            analytics_tools_used: set[str] = set()

            if wb_user_context is None:
                async for stream_event in self._stream_agent_events(
                    messages, config,
                    input_check_task=input_check_task,
                    analytics_tools_used=analytics_tools_used,
                ):
                    yield agent_service_pb2.GenerateAnswerResponse(event=stream_event)
            else:
                with bind_wb_user_context(wb_user_context):
                    async for stream_event in self._stream_agent_events(
                        messages, config,
                        input_check_task=input_check_task,
                        analytics_tools_used=analytics_tools_used,
                    ):
                        yield agent_service_pb2.GenerateAnswerResponse(event=stream_event)

            if analytics_tools_used:
                suggestions = await self._generate_follow_up_suggestions(
                    request.query, analytics_tools_used
                )
                if suggestions:
                    yield agent_service_pb2.GenerateAnswerResponse(
                        event=agent_pb2.StreamEvent(
                            follow_up_suggestions=agent_pb2.FollowUpSuggestionsEvent(
                                suggestions=suggestions
                            )
                        )
                    )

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
