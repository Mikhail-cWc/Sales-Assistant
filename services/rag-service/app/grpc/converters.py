from datetime import datetime
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from google.protobuf.timestamp_pb2 import Timestamp

from api.gen.py.assistant.v1.message import message_pb2
from api.gen.py.assistant.v1.rag import rag_pb2, rag_service_pb2

from ..models.message import Message, MessageRole
from ..models.rag import RAGRequest, RAGResponse


def proto_to_message(proto_msg: message_pb2.Message) -> Message:
    """
    Конвертирует proto Message в внутреннюю модель Message.

    :param proto_msg: Proto сообщение
    :returns: Внутренняя модель Message
    """
    if proto_msg.message_type == message_pb2.MESSAGE_TYPE_USER:
        role = MessageRole.USER
    elif proto_msg.message_type == message_pb2.MESSAGE_TYPE_ASSISTANT:
        role = MessageRole.ASSISTANT
    else:
        role = MessageRole.USER

    created_at = None
    if proto_msg.HasField("created_at"):
        timestamp = proto_msg.created_at
        created_at = datetime.fromtimestamp(timestamp.seconds + timestamp.nanos / 1e9)

    return Message(
        role=role,
        content=proto_msg.content,
        message_id=proto_msg.message_id if proto_msg.message_id else None,
        dialog_id=proto_msg.dialog_id if proto_msg.dialog_id else None,
        created_at=created_at,
    )


def message_to_proto(msg: Message) -> message_pb2.Message:
    """
    Конвертирует внутреннюю модель Message в proto Message.

    :param msg: Внутренняя модель Message
    :returns: Proto сообщение
    """
    if msg.role == MessageRole.USER:
        message_type = message_pb2.MESSAGE_TYPE_USER
    elif msg.role == MessageRole.ASSISTANT:
        message_type = message_pb2.MESSAGE_TYPE_ASSISTANT
    else:
        message_type = message_pb2.MESSAGE_TYPE_UNSPECIFIED

    proto_msg = message_pb2.Message(
        content=msg.content,
        message_type=message_type,
    )

    if msg.message_id:
        proto_msg.message_id = msg.message_id
    if msg.dialog_id:
        proto_msg.dialog_id = msg.dialog_id
    if msg.created_at:
        timestamp = proto_msg.created_at
        timestamp.FromDatetime(msg.created_at)

    return proto_msg


def proto_to_rag_request(
    proto_request: rag_service_pb2.GenerateAnswerRequest,
) -> RAGRequest:
    """
    Конвертирует proto GenerateAnswerRequest в RAGRequest.

    :param proto_request: Proto запрос
    :returns: Внутренняя модель RAGRequest
    """

    context = (
        [proto_to_message(msg) for msg in proto_request.context] if proto_request.context else []
    )

    top_k = int(proto_request.top_k) if proto_request.top_k > 0 else 0

    return RAGRequest(
        query=proto_request.query,
        context=context,
        top_k=top_k,
        user_id=proto_request.user_id if proto_request.user_id else "",
        session_id=proto_request.session_id if proto_request.session_id else "",
    )


def rag_response_to_proto(
    rag_response: RAGResponse,
) -> rag_service_pb2.GenerateAnswerResponse:
    """
    Конвертирует RAGResponse в proto GenerateAnswerResponse.

    :param rag_response: Внутренняя модель RAGResponse
    :returns: Proto ответ
    """
    metadata = rag_pb2.RAGMetadata(source_urls=rag_response.sources)

    response = rag_service_pb2.GenerateAnswerResponse()
    response.metadata.CopyFrom(metadata)

    return response
