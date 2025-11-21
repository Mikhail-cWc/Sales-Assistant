import logging
from typing import Any, Callable

import grpc

from .tracer import Tracer

logger = logging.getLogger(__name__)


class TracingInterceptor(grpc.ServerInterceptor):
    """
    gRPC interceptor для автоматической трассировки всех запросов.
    """

    def __init__(self, tracer: Tracer):
        """
        Инициализация interceptor.

        :param tracer: Tracer для создания traces
        """
        self.tracer = tracer
        logger.debug("TracingInterceptor initialized")

    def intercept_service(
        self,
        continuation: Callable[[grpc.HandlerCallDetails], grpc.RpcMethodHandler],
        handler_call_details: grpc.HandlerCallDetails,
    ) -> grpc.RpcMethodHandler:
        """
        Перехватывает gRPC вызовы и добавляет трассировку.

        :param continuation: Функция для продолжения обработки
        :param handler_call_details: Детали вызова handler
        :returns: Обернутый handler с трассировкой
        """
        handler = continuation(handler_call_details)

        if not handler.request_streaming and not handler.response_streaming:
            # Unary-Unary
            return self._wrap_unary_unary(handler, handler_call_details)
        elif not handler.request_streaming and handler.response_streaming:
            # Unary-Stream
            return self._wrap_unary_stream(handler, handler_call_details)
        elif handler.request_streaming and not handler.response_streaming:
            # Stream-Unary
            return self._wrap_stream_unary(handler, handler_call_details)
        else:
            # Stream-Stream
            return self._wrap_stream_stream(handler, handler_call_details)

    def _wrap_unary_unary(
        self, handler: grpc.RpcMethodHandler, handler_call_details: grpc.HandlerCallDetails
    ) -> grpc.RpcMethodHandler:
        """Обертка для Unary-Unary вызовов."""
        original_handler = handler.unary_unary

        def tracing_wrapper(request: Any, context: grpc.ServicerContext) -> Any:
            method_name = handler_call_details.method
            trace_name = f"grpc.{method_name}"

            with self.tracer.start_trace(
                name=trace_name,
                metadata={
                    "grpc_method": method_name,
                    "grpc_type": "unary_unary",
                },
            ) as trace:
                try:
                    if hasattr(request, "query"):
                        trace.set_attribute("input", request.query)
                    if hasattr(request, "top_k"):
                        trace.set_attribute("request_top_k", request.top_k)

                    response = original_handler(request, context)

                    if hasattr(response, "chunk"):
                        trace.set_attribute("response_type", "chunk")
                    if hasattr(response, "complete_answer"):
                        trace.set_attribute("response_type", "complete_answer")
                        if response.complete_answer:
                            trace.set_attribute("output", response.complete_answer)
                            trace.set_attribute("response_length", len(response.complete_answer))

                    status_code = context.code()
                    if status_code is not None:
                        trace.set_attribute("grpc_status_code", status_code.name)
                    trace.set_status("success")

                    return response
                except Exception as e:
                    trace.set_status("error", str(e))
                    trace.set_attribute("error_type", type(e).__name__)
                    status_code = context.code()
                    if status_code is not None:
                        trace.set_attribute("grpc_status_code", status_code.name)
                    raise
                finally:
                    # Принудительно отправляем трейс в Langfuse
                    self.tracer.flush()

        return grpc.unary_unary_rpc_method_handler(
            tracing_wrapper,
            request_deserializer=handler.request_deserializer,
            response_serializer=handler.response_serializer,
        )

    def _wrap_unary_stream(
        self, handler: grpc.RpcMethodHandler, handler_call_details: grpc.HandlerCallDetails
    ) -> grpc.RpcMethodHandler:
        """Обертка для Unary-Stream вызовов."""
        original_handler = handler.unary_stream

        def tracing_wrapper(request: Any, context: grpc.ServicerContext) -> Any:
            method_name = handler_call_details.method
            trace_name = f"grpc.{method_name}"

            with self.tracer.start_trace(
                name=trace_name,
                metadata={
                    "grpc_method": method_name,
                    "grpc_type": "unary_stream",
                },
            ) as trace:
                try:
                    # Логируем метаданные запроса
                    if hasattr(request, "query"):
                        trace.set_attribute("input", request.query)
                    if hasattr(request, "top_k"):
                        trace.set_attribute("request_top_k", request.top_k)

                    chunk_count = 0
                    full_content = []

                    # Выполняем запрос и отслеживаем стрим
                    for response in original_handler(request, context):
                        chunk_count += 1
                        if hasattr(response, "chunk") and response.chunk:
                            full_content.append(response.chunk)
                        yield response

                    trace.set_attribute("chunk_count", chunk_count)
                    if full_content:
                        trace.set_attribute("output", "".join(full_content))
                        trace.set_attribute("total_content_length", len("".join(full_content)))
                    status_code = context.code()
                    if status_code is not None:
                        trace.set_attribute("grpc_status_code", status_code.name)
                    trace.set_status("success")

                except Exception as e:
                    trace.set_status("error", str(e))
                    trace.set_attribute("error_type", type(e).__name__)
                    status_code = context.code()
                    if status_code is not None:
                        trace.set_attribute("grpc_status_code", status_code.name)
                    raise
                finally:
                    # Принудительно отправляем трейс в Langfuse
                    self.tracer.flush()

        return grpc.unary_stream_rpc_method_handler(
            tracing_wrapper,
            request_deserializer=handler.request_deserializer,
            response_serializer=handler.response_serializer,
        )

    def _wrap_stream_unary(
        self, handler: grpc.RpcMethodHandler, handler_call_details: grpc.HandlerCallDetails
    ) -> grpc.RpcMethodHandler:
        """Обертка для Stream-Unary вызовов."""
        original_handler = handler.stream_unary

        def tracing_wrapper(request_iterator: Any, context: grpc.ServicerContext) -> Any:
            method_name = handler_call_details.method
            trace_name = f"grpc.{method_name}"

            with self.tracer.start_trace(
                name=trace_name,
                metadata={
                    "grpc_method": method_name,
                    "grpc_type": "stream_unary",
                },
            ) as trace:
                try:
                    request_count = 0
                    for request in request_iterator:
                        request_count += 1

                    trace.set_attribute("request_count", request_count)
                    status_code = context.code()
                    if status_code is not None:
                        trace.set_attribute("grpc_status_code", status_code.name)

                    response = original_handler(request_iterator, context)
                    if hasattr(response, "complete_answer"):
                        trace.set_attribute("output", response.complete_answer)
                        trace.set_attribute("response_length", len(response.complete_answer))
                    status_code = context.code()
                    if status_code is not None:
                        trace.set_attribute("grpc_status_code", status_code.name)
                    trace.set_status("success")
                    return response
                except Exception as e:
                    trace.set_status("error", str(e))
                    trace.set_attribute("error_type", type(e).__name__)
                    status_code = context.code()
                    if status_code is not None:
                        trace.set_attribute("grpc_status_code", status_code.name)
                    raise
                finally:
                    # Принудительно отправляем трейс в Langfuse
                    self.tracer.flush()

        return grpc.stream_unary_rpc_method_handler(
            tracing_wrapper,
            request_deserializer=handler.request_deserializer,
            response_serializer=handler.response_serializer,
        )

    def _wrap_stream_stream(
        self, handler: grpc.RpcMethodHandler, handler_call_details: grpc.HandlerCallDetails
    ) -> grpc.RpcMethodHandler:
        """Обертка для Stream-Stream вызовов."""
        original_handler = handler.stream_stream

        def tracing_wrapper(request_iterator: Any, context: grpc.ServicerContext) -> Any:
            method_name = handler_call_details.method
            trace_name = f"grpc.{method_name}"

            with self.tracer.start_trace(
                name=trace_name,
                metadata={
                    "grpc_method": method_name,
                    "grpc_type": "stream_stream",
                },
            ) as trace:
                try:
                    request_count = 0
                    chunk_count = 0
                    full_content = []
                    for request in request_iterator:
                        request_count += 1

                    for response in original_handler(request_iterator, context):
                        chunk_count += 1
                        if hasattr(response, "complete_answer"):
                            full_content.append(response.complete_answer)
                        yield response

                    trace.set_attribute("request_count", request_count)
                    trace.set_attribute("chunk_count", chunk_count)
                    if full_content:
                        trace.set_attribute("output", "".join(full_content))
                        trace.set_attribute("response_length", len("".join(full_content)))
                    status_code = context.code()
                    if status_code is not None:
                        trace.set_attribute("grpc_status_code", status_code.name)
                    trace.set_status("success")

                except Exception as e:
                    trace.set_status("error", str(e))
                    trace.set_attribute("error_type", type(e).__name__)
                    status_code = context.code()
                    if status_code is not None:
                        trace.set_attribute("grpc_status_code", status_code.name)
                    raise
                finally:
                    # Принудительно отправляем трейс в Langfuse
                    self.tracer.flush()

        return grpc.stream_stream_rpc_method_handler(
            tracing_wrapper,
            request_deserializer=handler.request_deserializer,
            response_serializer=handler.response_serializer,
        )
