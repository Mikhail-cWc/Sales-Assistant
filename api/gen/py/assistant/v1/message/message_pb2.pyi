import datetime

from google.protobuf import timestamp_pb2 as _timestamp_pb2
from google.protobuf.internal import containers as _containers
from google.protobuf.internal import enum_type_wrapper as _enum_type_wrapper
from google.protobuf import descriptor as _descriptor
from google.protobuf import message as _message
from collections.abc import Iterable as _Iterable, Mapping as _Mapping
from typing import ClassVar as _ClassVar, Optional as _Optional, Union as _Union

DESCRIPTOR: _descriptor.FileDescriptor

class MessageType(int, metaclass=_enum_type_wrapper.EnumTypeWrapper):
    __slots__ = ()
    MESSAGE_TYPE_UNSPECIFIED: _ClassVar[MessageType]
    MESSAGE_TYPE_USER: _ClassVar[MessageType]
    MESSAGE_TYPE_ASSISTANT: _ClassVar[MessageType]
MESSAGE_TYPE_UNSPECIFIED: MessageType
MESSAGE_TYPE_USER: MessageType
MESSAGE_TYPE_ASSISTANT: MessageType

class Message(_message.Message):
    __slots__ = ("message_id", "dialog_id", "content", "message_type", "created_at", "source_urls", "reaction")
    MESSAGE_ID_FIELD_NUMBER: _ClassVar[int]
    DIALOG_ID_FIELD_NUMBER: _ClassVar[int]
    CONTENT_FIELD_NUMBER: _ClassVar[int]
    MESSAGE_TYPE_FIELD_NUMBER: _ClassVar[int]
    CREATED_AT_FIELD_NUMBER: _ClassVar[int]
    SOURCE_URLS_FIELD_NUMBER: _ClassVar[int]
    REACTION_FIELD_NUMBER: _ClassVar[int]
    message_id: str
    dialog_id: str
    content: str
    message_type: MessageType
    created_at: _timestamp_pb2.Timestamp
    source_urls: _containers.RepeatedScalarFieldContainer[str]
    reaction: str
    def __init__(self, message_id: _Optional[str] = ..., dialog_id: _Optional[str] = ..., content: _Optional[str] = ..., message_type: _Optional[_Union[MessageType, str]] = ..., created_at: _Optional[_Union[datetime.datetime, _timestamp_pb2.Timestamp, _Mapping]] = ..., source_urls: _Optional[_Iterable[str]] = ..., reaction: _Optional[str] = ...) -> None: ...
