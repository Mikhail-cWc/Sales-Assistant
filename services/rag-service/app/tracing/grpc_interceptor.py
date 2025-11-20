"""
TODO: реализовать gRPC interceptor для трейсинга запросов.
"""

import logging
from typing import Any, Callable

import grpc

logger = logging.getLogger(__name__)


class TracingInterceptor(grpc.ServerInterceptor):
    def __init__(self, tracer: Any = None):
        self.tracer = tracer
        logger.debug("TracingInterceptor initialized")

    def intercept_service(
        self,
        continuation: Callable[[grpc.HandlerCallDetails], grpc.RpcMethodHandler],
        handler_call_details: grpc.HandlerCallDetails,
    ) -> grpc.RpcMethodHandler:
        """
        TODO: реализовать трейсинг запросов.
        """
        return continuation(handler_call_details)
