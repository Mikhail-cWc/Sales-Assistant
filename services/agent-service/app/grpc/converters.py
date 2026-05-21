from datetime import datetime

from api.gen.py.assistant.v1.message import message_pb2
from api.gen.py.assistant.v1.agent import agent_pb2, agent_service_pb2

from ..models.message import Message, MessageRole
from ..models.rag import RAGRequest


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


def proto_to_agent_request(
    proto_request: agent_service_pb2.GenerateAnswerRequest,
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


_TOOL_NAME_MAP = {
    "rag_search":        agent_pb2.TOOL_NAME_RAG_SEARCH,
    "wb_news":           agent_pb2.TOOL_NAME_WB_NEWS,
    "product_search":    agent_pb2.TOOL_NAME_PRODUCT_SEARCH,
    "funnel_overview":   agent_pb2.TOOL_NAME_FUNNEL_OVERVIEW,
    "funnel_history":    agent_pb2.TOOL_NAME_FUNNEL_HISTORY,
    "search_overview":   agent_pb2.TOOL_NAME_SEARCH_OVERVIEW,
    "search_texts":      agent_pb2.TOOL_NAME_SEARCH_TEXTS,
    "search_orders":     agent_pb2.TOOL_NAME_SEARCH_ORDERS,
    "stock_snapshot":             agent_pb2.TOOL_NAME_STOCK_SNAPSHOT,
    "product_diagnose":           agent_pb2.TOOL_NAME_PRODUCT_DIAGNOSE,
    "product_events_calendar":    agent_pb2.TOOL_NAME_PRODUCT_EVENTS_CALENDAR,
}


def tool_name_to_proto(name: str) -> agent_pb2.ToolName:
    return _TOOL_NAME_MAP.get(name, agent_pb2.TOOL_NAME_UNSPECIFIED)
