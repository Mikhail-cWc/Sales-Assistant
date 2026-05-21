import logging

import grpc.aio
from langchain_openrouter import ChatOpenRouter
from langfuse import Langfuse
from langfuse.langchain import CallbackHandler as LangfuseCallbackHandler
from langgraph.checkpoint.memory import InMemorySaver

from api.gen.py.assistant.v1.agent import agent_service_pb2_grpc

from ..agent.graph import create_sales_assistant_agent, load_classifier_prompts
from ..agent.security import SecurityGuard
from ..agent.tools.funnel import create_funnel_history_tool, create_funnel_overview_tool
from ..agent.tools.product_search import create_product_search_tool
from ..agent.tools.rag_search import create_rag_search_tool
from ..agent.tools.search import (
    create_search_orders_tool,
    create_search_overview_tool,
    create_search_texts_tool,
)
from ..agent.tools.session_cache import SessionToolCache
from ..agent.tools.events import create_product_events_calendar_tool
from ..agent.tools.stock import create_product_diagnose_tool, create_stock_snapshot_tool
from ..agent.tools.wb_news import create_wb_news_tool
from ..config import Config
from ..embeddings.openai_compatible import OpenAICompatibleEmbeddings
from ..integrations.wb import WBServiceFactory
from ..rag.prompts import SYSTEM_PROMPT
from ..rag.retriever import DocumentRetriever
from ..vector_store.qdrant import QdrantVectorStoreManager
from .agent_service import AgentServiceServicer

logger = logging.getLogger(__name__)


async def create_grpc_server(config: Config) -> grpc.aio.Server:
    logger.info("Initializing dependencies...")
    graph_checkpointer = InMemorySaver()
    session_tool_cache = SessionToolCache()

    embeddings = OpenAICompatibleEmbeddings(
        api_key=config.embeddings.api_key,
        model=config.embeddings.model,
        base_url=config.embeddings.base_url,
        timeout=config.embeddings.timeout,
        max_retries=config.embeddings.max_retries,
        vector_size=config.embeddings.vector_size,
    )

    vector_store = QdrantVectorStoreManager(
        qdrant_url=config.qdrant.url,
        embeddings=embeddings,
        vector_size=config.embeddings.vector_size,
    )

    llm = ChatOpenRouter(
        model=config.llm.model,
        api_key=config.llm.api_key,
        base_url=config.llm.base_url,
        timeout=config.llm.timeout,
        max_retries=config.llm.max_retries,
        streaming=True,
    )

    retriever = DocumentRetriever(
        vector_store=vector_store,
        embeddings=embeddings,
        default_top_k=config.rag.default_top_k,
    )

    rag_tool = create_rag_search_tool(
        retriever=retriever,
        default_top_k=config.rag.default_top_k,
        score_threshold=config.rag.score_threshold,
        relative_threshold=config.rag.relative_threshold,
        score_drop_threshold=config.rag.score_drop_threshold,
    )
    tools = [rag_tool]

    wb_service_factory = None
    if config.wb_integration.enabled:
        wb_service_factory = WBServiceFactory(config.wb_integration)
        tools.append(
            create_wb_news_tool(
                wb_service_factory,
                session_tool_cache=session_tool_cache,
                ttl_seconds=config.wb_integration.cache_ttl.news_seconds,
            )
        )
        analytics_ttl = config.wb_integration.cache_ttl.analytics_seconds
        tools.append(
            create_funnel_overview_tool(
                wb_service_factory,
                session_tool_cache=session_tool_cache,
                ttl_seconds=analytics_ttl,
            )
        )
        tools.append(
            create_funnel_history_tool(
                wb_service_factory,
                session_tool_cache=session_tool_cache,
                ttl_seconds=analytics_ttl,
            )
        )
        tools.append(
            create_search_overview_tool(
                wb_service_factory,
                session_tool_cache=session_tool_cache,
                ttl_seconds=analytics_ttl,
            )
        )
        tools.append(
            create_search_texts_tool(
                wb_service_factory,
                session_tool_cache=session_tool_cache,
                ttl_seconds=analytics_ttl,
            )
        )
        tools.append(
            create_search_orders_tool(
                wb_service_factory,
                session_tool_cache=session_tool_cache,
                ttl_seconds=analytics_ttl,
            )
        )
        tools.append(
            create_stock_snapshot_tool(
                wb_service_factory,
                session_tool_cache=session_tool_cache,
                ttl_seconds=analytics_ttl,
            )
        )
        tools.append(
            create_product_diagnose_tool(
                wb_service_factory,
                session_tool_cache=session_tool_cache,
                ttl_seconds=analytics_ttl,
            )
        )
        tools.append(
            create_product_search_tool(
                wb_service_factory,
                session_tool_cache=session_tool_cache,
                ttl_seconds=config.wb_integration.cache_ttl.catalog_seconds,
            )
        )
        tools.append(
            create_product_events_calendar_tool(
                wb_service_factory,
                session_tool_cache=session_tool_cache,
                ttl_seconds=analytics_ttl,
            )
        )
        logger.info(
            "WB integration enabled with source policy",
            extra={
                "default_source_mode": config.wb_integration.source_mode,
            },
        )
    else:
        logger.info("WB integration disabled by configuration")

    security_guard = None
    classifier_llm = None
    if config.security.enabled:
        security_guard = SecurityGuard(config.security)
        if config.security.classifier_model == config.llm.model:
            classifier_llm = llm
            logger.info(
                "Security classifier reusing main LLM instance (model=%s)", config.llm.model
            )
        else:
            classifier_llm = ChatOpenRouter(
                model=config.security.classifier_model,
                api_key=config.security.classifier_api_key,
                base_url=config.security.classifier_base_url,
                timeout=config.security.classifier_timeout,
                max_retries=2,
                streaming=False,
            )
            logger.info(
                "Security classifier LLM initialized (model=%s)",
                config.security.classifier_model,
            )

    agent = create_sales_assistant_agent(
        llm,
        tools,
        SYSTEM_PROMPT,
        checkpointer=graph_checkpointer,
    )

    input_prompt_cfg = None
    if config.security.enabled and classifier_llm:
        prompts = load_classifier_prompts()
        input_prompt_cfg = prompts["input_classifier"]

    langfuse_handler = None
    langfuse_client = None
    if config.langfuse.enabled:
        langfuse_client = Langfuse()
        langfuse_handler = LangfuseCallbackHandler()
        logger.info("Langfuse callback handler initialized")

    server = grpc.aio.server()

    agent_service = AgentServiceServicer(
        agent,
        langfuse_handler,
        wb_api_token=config.wb_integration.api_token if config.wb_integration.enabled else "",
        security_guard=security_guard,
        classifier_llm=classifier_llm,
        input_prompt_cfg=input_prompt_cfg,
        langfuse_client=langfuse_client,
    )
    agent_service_pb2_grpc.add_AgentServiceServicer_to_server(agent_service, server)
    setattr(server, "_wb_service_factory", wb_service_factory)
    setattr(server, "_session_tool_cache", session_tool_cache)

    logger.info("gRPC server created and configured")
    return server


async def start_grpc_server(config: Config) -> None:
    server = await create_grpc_server(config)

    listen_addr = f"[::]:{config.grpc.port}"
    server.add_insecure_port(listen_addr)
    await server.start()

    logger.info(f"gRPC server started on {listen_addr}")

    try:
        await server.wait_for_termination()
    except KeyboardInterrupt:
        logger.info("Shutting down gRPC server...")
        await server.stop(grace=5)
        logger.info("gRPC server stopped")
    finally:
        wb_service_factory = getattr(server, "_wb_service_factory", None)
        if wb_service_factory:
            await wb_service_factory.aclose()
        session_tool_cache = getattr(server, "_session_tool_cache", None)
        if session_tool_cache:
            await session_tool_cache.aclose()
