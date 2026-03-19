import logging

import grpc.aio
from langchain_openai import ChatOpenAI
from langfuse.langchain import CallbackHandler as LangfuseCallbackHandler

from api.gen.py.assistant.v1.agent import agent_service_pb2_grpc

from ..agent.graph import create_sales_assistant_agent
from ..agent.tools.analytics import create_analytics_tool
from ..agent.tools.rag_search import create_rag_search_tool
from ..agent.tools.wb_news import create_wb_news_tool
from ..config import Config
from ..embeddings.openai_compatible import OpenAICompatibleEmbeddings
from ..integrations.wb import WBAnalyticsClient, WBAnalyticsService, WBSellerNewsClient
from ..integrations.wb.analytics_cache import TTLCache
from ..rag.prompts import SYSTEM_PROMPT
from ..rag.retriever import DocumentRetriever
from ..vector_store.qdrant import QdrantVectorStoreManager
from .agent_service import AgentServiceServicer

logger = logging.getLogger(__name__)


async def create_grpc_server(config: Config) -> grpc.aio.Server:
    logger.info("Initializing dependencies...")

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

    llm = ChatOpenAI(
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

    wb_client = None
    if config.wb.enabled:
        wb_client = WBSellerNewsClient(
            api_token=config.wb.api_token,
            base_url=config.wb.base_url,
            timeout_seconds=config.wb.timeout_seconds,
            max_retries=config.wb.max_retries,
            retry_base_delay_seconds=config.wb.retry_base_delay_seconds,
            retry_max_delay_seconds=config.wb.retry_max_delay_seconds,
        )
        tools.append(create_wb_news_tool(wb_client))
        logger.info("WB news tool enabled")
    else:
        logger.info("WB news tool disabled by configuration")

    analytics_client = None
    if config.wb_analytics.enabled:
        analytics_cache = TTLCache()
        analytics_client = WBAnalyticsClient(
            analytics_api_token=config.wb_analytics.analytics_api_token,
            timeout_seconds=config.wb_analytics.timeout_seconds,
            max_retries=config.wb_analytics.max_retries,
            retry_base_delay_seconds=config.wb_analytics.retry_base_delay_seconds,
            retry_max_delay_seconds=config.wb_analytics.retry_max_delay_seconds,
        )
        analytics_service = WBAnalyticsService(
            client=analytics_client, cache=analytics_cache
        )
        tools.append(create_analytics_tool(analytics_service))
        logger.info("WB analytics tool enabled")
    else:
        logger.info("WB analytics tool disabled by configuration")

    agent = create_sales_assistant_agent(llm, tools, SYSTEM_PROMPT)

    langfuse_handler = None
    if config.langfuse.enabled:
        langfuse_handler = LangfuseCallbackHandler()
        logger.info("Langfuse callback handler initialized")

    server = grpc.aio.server()

    agent_service = AgentServiceServicer(agent, langfuse_handler)
    agent_service_pb2_grpc.add_AgentServiceServicer_to_server(agent_service, server)
    setattr(server, "_wb_client", wb_client)
    setattr(server, "_analytics_client", analytics_client)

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
        wb_client = getattr(server, "_wb_client", None)
        if wb_client:
            await wb_client.aclose()
        analytics_client = getattr(server, "_analytics_client", None)
        if analytics_client:
            await analytics_client.aclose()
