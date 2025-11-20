"""
TODO: реализовать middleware для логирования gRPC запросов.
"""

import logging
from typing import Callable

logger = logging.getLogger(__name__)


def log_grpc_request(method_name: str, request: any, context: any) -> Callable[[], None]:
    logger.debug(f"gRPC request: {method_name}")

    def log_response():
        logger.debug(f"gRPC response: {method_name}")

    return log_response
