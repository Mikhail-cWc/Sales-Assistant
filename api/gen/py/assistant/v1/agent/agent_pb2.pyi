from google.protobuf.internal import containers as _containers
from google.protobuf import descriptor as _descriptor
from google.protobuf import message as _message
from collections.abc import Iterable as _Iterable
from typing import ClassVar as _ClassVar, Optional as _Optional

DESCRIPTOR: _descriptor.FileDescriptor

class AgentMetadata(_message.Message):
    __slots__ = ("source_urls",)
    SOURCE_URLS_FIELD_NUMBER: _ClassVar[int]
    source_urls: _containers.RepeatedScalarFieldContainer[str]
    def __init__(self, source_urls: _Optional[_Iterable[str]] = ...) -> None: ...
