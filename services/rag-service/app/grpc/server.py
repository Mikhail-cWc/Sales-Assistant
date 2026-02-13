import logging

import grpc.aio
from langchain_openai import ChatOpenAI
from langfuse.callback import CallbackHandler as LangfuseCallbackHandler

from api.gen.py.assistant.v1.rag import rag_service_pb2_grpc

from ..agent.graph import create_sales_assistant_agent
from ..agent.tools.rag_search import create_rag_search_tool
from ..config import Config
from ..embeddings.openai_compatible import OpenAICompatibleEmbeddings
from ..rag.prompts import SYSTEM_PROMPT
from ..rag.retriever import DocumentRetriever
from ..vectore_store.qdrant import QdrantVectorStoreManager
from .rag_service import RAGServiceServicer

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

    agent = create_sales_assistant_agent(llm, tools, SYSTEM_PROMPT)

    langfuse_handler = None
    if config.langfuse.enabled:
        langfuse_handler = LangfuseCallbackHandler(
            secret_key=config.langfuse.secret_key,
            public_key=config.langfuse.public_key,
            host=config.langfuse.host,
        )
        logger.info("Langfuse callback handler initialized")

    server = grpc.aio.server()

    rag_service = RAGServiceServicer(agent, langfuse_handler)
    rag_service_pb2_grpc.add_RAGServiceServicer_to_server(rag_service, server)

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
