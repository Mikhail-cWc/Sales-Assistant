from assistant.v1.chat import chat_pb2 as _chat_pb2
from assistant.v1.rag import rag_pb2 as _rag_pb2
from assistant.v1.message import message_pb2 as _message_pb2
from google.protobuf import empty_pb2 as _empty_pb2
from google.protobuf.internal import containers as _containers
from google.protobuf import descriptor as _descriptor
from google.protobuf import message as _message
from typing import ClassVar as _ClassVar, Iterable as _Iterable, Mapping as _Mapping, Optional as _Optional, Union as _Union

DESCRIPTOR: _descriptor.FileDescriptor

class ListDialogsRequest(_message.Message):
    __slots__ = ("page_size", "page_token")
    PAGE_SIZE_FIELD_NUMBER: _ClassVar[int]
    PAGE_TOKEN_FIELD_NUMBER: _ClassVar[int]
    page_size: int
    page_token: str
    def __init__(self, page_size: _Optional[int] = ..., page_token: _Optional[str] = ...) -> None: ...

class ListDialogsResponse(_message.Message):
    __slots__ = ("dialogs", "next_page_token")
    DIALOGS_FIELD_NUMBER: _ClassVar[int]
    NEXT_PAGE_TOKEN_FIELD_NUMBER: _ClassVar[int]
    dialogs: _containers.RepeatedCompositeFieldContainer[_chat_pb2.Dialog]
    next_page_token: str
    def __init__(self, dialogs: _Optional[_Iterable[_Union[_chat_pb2.Dialog, _Mapping]]] = ..., next_page_token: _Optional[str] = ...) -> None: ...

class DeleteDialogRequest(_message.Message):
    __slots__ = ("dialog_id",)
    DIALOG_ID_FIELD_NUMBER: _ClassVar[int]
    dialog_id: str
    def __init__(self, dialog_id: _Optional[str] = ...) -> None: ...

class SendMessageRequest(_message.Message):
    __slots__ = ("dialog_id", "content", "message_type")
    DIALOG_ID_FIELD_NUMBER: _ClassVar[int]
    CONTENT_FIELD_NUMBER: _ClassVar[int]
    MESSAGE_TYPE_FIELD_NUMBER: _ClassVar[int]
    dialog_id: str
    content: str
    message_type: _message_pb2.MessageType
    def __init__(self, dialog_id: _Optional[str] = ..., content: _Optional[str] = ..., message_type: _Optional[_Union[_message_pb2.MessageType, str]] = ...) -> None: ...

class SendMessageResponse(_message.Message):
    __slots__ = ("chunk", "complete_message", "rag_metadata")
    CHUNK_FIELD_NUMBER: _ClassVar[int]
    COMPLETE_MESSAGE_FIELD_NUMBER: _ClassVar[int]
    RAG_METADATA_FIELD_NUMBER: _ClassVar[int]
    chunk: str
    complete_message: _message_pb2.Message
    rag_metadata: _rag_pb2.RAGMetadata
    def __init__(self, chunk: _Optional[str] = ..., complete_message: _Optional[_Union[_message_pb2.Message, _Mapping]] = ..., rag_metadata: _Optional[_Union[_rag_pb2.RAGMetadata, _Mapping]] = ...) -> None: ...

class ListMessagesRequest(_message.Message):
    __slots__ = ("dialog_id", "page_size", "page_token")
    DIALOG_ID_FIELD_NUMBER: _ClassVar[int]
    PAGE_SIZE_FIELD_NUMBER: _ClassVar[int]
    PAGE_TOKEN_FIELD_NUMBER: _ClassVar[int]
    dialog_id: str
    page_size: int
    page_token: str
    def __init__(self, dialog_id: _Optional[str] = ..., page_size: _Optional[int] = ..., page_token: _Optional[str] = ...) -> None: ...

class ListMessagesResponse(_message.Message):
    __slots__ = ("messages", "next_page_token")
    MESSAGES_FIELD_NUMBER: _ClassVar[int]
    NEXT_PAGE_TOKEN_FIELD_NUMBER: _ClassVar[int]
    messages: _containers.RepeatedCompositeFieldContainer[_message_pb2.Message]
    next_page_token: str
    def __init__(self, messages: _Optional[_Iterable[_Union[_message_pb2.Message, _Mapping]]] = ..., next_page_token: _Optional[str] = ...) -> None: ...
