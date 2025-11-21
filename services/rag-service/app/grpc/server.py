import logging
from concurrent import futures

import grpc

from api.gen.py.assistant.v1.rag import rag_service_pb2_grpc

from ..config import Config
from ..embeddings.openai_compatible import OpenAICompatibleEmbeddings
from ..llm.openrouter_llm import OpenRouterLLM
from ..rag.pipeline import RAGPipeline
from ..tracing.grpc_interceptor import TracingInterceptor
from ..tracing.tracer import Tracer
from ..vectore_store.qdrant import QdrantVectorStoreManager
from .rag_service import RAGServiceServicer

logger = logging.getLogger(__name__)


def create_grpc_server(config: Config) -> grpc.Server:
    """
    Создает и настраивает gRPC сервер.

    :param config: Конфигурация сервиса
    :returns: Настроенный gRPC сервер
    """
    logger.info("Initializing dependencies...")

    tracer = None
    if config.langfuse.enabled:
        tracer = Tracer(
            secret_key=config.langfuse.secret_key,
            public_key=config.langfuse.public_key,
            host=config.langfuse.host,
            enabled=config.langfuse.enabled,
            service_name="rag-service",
        )
        logger.info("Tracer initialized for RAG pipeline")
    else:
        logger.info("Tracing is disabled, skipping tracer setup")

    embeddings = OpenAICompatibleEmbeddings(
        api_key=config.embeddings.api_key,
        model=config.embeddings.model,
        base_url=config.embeddings.base_url,
        timeout=config.embeddings.timeout,
        max_retries=config.embeddings.max_retries,
        vector_size=config.embeddings.vector_size,
        tracer=tracer,
    )

    vector_store = QdrantVectorStoreManager(
        qdrant_url=config.qdrant.url,
        embeddings=embeddings,
        vector_size=config.embeddings.vector_size,
    )

    llm = OpenRouterLLM(
        api_key=config.llm.api_key,
        model=config.llm.model,
        base_url=config.llm.base_url,
        timeout=config.llm.timeout,
        max_retries=config.llm.max_retries,
        tracer=tracer,
    )

    rag_pipeline = RAGPipeline(
        llm=llm,
        vector_store=vector_store,
        default_top_k=config.rag.default_top_k,
        cache_enabled=config.rag.cache_enabled,
        cache_threshold=config.rag.cache_threshold,
        tracer=tracer,
    )

    if tracer:
        tracing_interceptor = TracingInterceptor(tracer)
        server = grpc.server(
            futures.ThreadPoolExecutor(max_workers=config.grpc.max_workers),
            interceptors=[tracing_interceptor],
        )
        logger.info("Tracing interceptor added to gRPC server")
    else:
        server = grpc.server(futures.ThreadPoolExecutor(max_workers=config.grpc.max_workers))
        logger.info("Tracing is disabled, skipping interceptor setup")

    rag_service = RAGServiceServicer(rag_pipeline)
    rag_service_pb2_grpc.add_RAGServiceServicer_to_server(rag_service, server)

    logger.info("gRPC server created and configured")
    return server


def start_grpc_server(config: Config) -> None:
    """
    Запускает gRPC сервер.

    :param config: Конфигурация сервиса
    """
    server = create_grpc_server(config)

    listen_addr = f"[::]:{config.grpc.port}"
    server.add_insecure_port(listen_addr)
    server.start()

    logger.info(f"gRPC server started on {listen_addr}")

    try:
        server.wait_for_termination()
    except KeyboardInterrupt:
        logger.info("Shutting down gRPC server...")
        server.stop(grace=5)
        logger.info("gRPC server stopped")
