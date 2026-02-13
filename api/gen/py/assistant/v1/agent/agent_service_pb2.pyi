from assistant.v1.agent import agent_pb2 as _agent_pb2
from assistant.v1.message import message_pb2 as _message_pb2
from google.protobuf.internal import containers as _containers
from google.protobuf import descriptor as _descriptor
from google.protobuf import message as _message
from collections.abc import Iterable as _Iterable, Mapping as _Mapping
from typing import ClassVar as _ClassVar, Optional as _Optional, Union as _Union

DESCRIPTOR: _descriptor.FileDescriptor

class GenerateAnswerRequest(_message.Message):
    __slots__ = ("query", "context", "top_k", "user_id", "session_id")
    QUERY_FIELD_NUMBER: _ClassVar[int]
    CONTEXT_FIELD_NUMBER: _ClassVar[int]
    TOP_K_FIELD_NUMBER: _ClassVar[int]
    USER_ID_FIELD_NUMBER: _ClassVar[int]
    SESSION_ID_FIELD_NUMBER: _ClassVar[int]
    query: str
    context: _containers.RepeatedCompositeFieldContainer[_message_pb2.Message]
    top_k: int
    user_id: str
    session_id: str
    def __init__(self, query: _Optional[str] = ..., context: _Optional[_Iterable[_Union[_message_pb2.Message, _Mapping]]] = ..., top_k: _Optional[int] = ..., user_id: _Optional[str] = ..., session_id: _Optional[str] = ...) -> None: ...

class GenerateAnswerResponse(_message.Message):
    __slots__ = ("chunk", "complete_answer", "metadata")
    CHUNK_FIELD_NUMBER: _ClassVar[int]
    COMPLETE_ANSWER_FIELD_NUMBER: _ClassVar[int]
    METADATA_FIELD_NUMBER: _ClassVar[int]
    chunk: str
    complete_answer: str
    metadata: _agent_pb2.AgentMetadata
    def __init__(self, chunk: _Optional[str] = ..., complete_answer: _Optional[str] = ..., metadata: _Optional[_Union[_agent_pb2.AgentMetadata, _Mapping]] = ...) -> None: ...
