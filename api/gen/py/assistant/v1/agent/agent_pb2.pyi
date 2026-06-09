from google.protobuf.internal import containers as _containers
from google.protobuf.internal import enum_type_wrapper as _enum_type_wrapper
from google.protobuf import descriptor as _descriptor
from google.protobuf import message as _message
from collections.abc import Iterable as _Iterable, Mapping as _Mapping
from typing import ClassVar as _ClassVar, Optional as _Optional, Union as _Union

DESCRIPTOR: _descriptor.FileDescriptor

class ToolName(int, metaclass=_enum_type_wrapper.EnumTypeWrapper):
    __slots__ = ()
    TOOL_NAME_UNSPECIFIED: _ClassVar[ToolName]
    TOOL_NAME_RAG_SEARCH: _ClassVar[ToolName]
    TOOL_NAME_WB_NEWS: _ClassVar[ToolName]
    TOOL_NAME_ANALYTICS: _ClassVar[ToolName]
    TOOL_NAME_PRODUCT_SEARCH: _ClassVar[ToolName]
    TOOL_NAME_FUNNEL_OVERVIEW: _ClassVar[ToolName]
    TOOL_NAME_FUNNEL_HISTORY: _ClassVar[ToolName]
    TOOL_NAME_SEARCH_OVERVIEW: _ClassVar[ToolName]
    TOOL_NAME_SEARCH_TEXTS: _ClassVar[ToolName]
    TOOL_NAME_SEARCH_ORDERS: _ClassVar[ToolName]
    TOOL_NAME_STOCK_SNAPSHOT: _ClassVar[ToolName]
    TOOL_NAME_PRODUCT_DIAGNOSE: _ClassVar[ToolName]
    TOOL_NAME_PRODUCT_EVENTS_CALENDAR: _ClassVar[ToolName]
TOOL_NAME_UNSPECIFIED: ToolName
TOOL_NAME_RAG_SEARCH: ToolName
TOOL_NAME_WB_NEWS: ToolName
TOOL_NAME_ANALYTICS: ToolName
TOOL_NAME_PRODUCT_SEARCH: ToolName
TOOL_NAME_FUNNEL_OVERVIEW: ToolName
TOOL_NAME_FUNNEL_HISTORY: ToolName
TOOL_NAME_SEARCH_OVERVIEW: ToolName
TOOL_NAME_SEARCH_TEXTS: ToolName
TOOL_NAME_SEARCH_ORDERS: ToolName
TOOL_NAME_STOCK_SNAPSHOT: ToolName
TOOL_NAME_PRODUCT_DIAGNOSE: ToolName
TOOL_NAME_PRODUCT_EVENTS_CALENDAR: ToolName

class AgentMetadata(_message.Message):
    __slots__ = ("source_urls", "total_tool_calls", "latency_ms")
    SOURCE_URLS_FIELD_NUMBER: _ClassVar[int]
    TOTAL_TOOL_CALLS_FIELD_NUMBER: _ClassVar[int]
    LATENCY_MS_FIELD_NUMBER: _ClassVar[int]
    source_urls: _containers.RepeatedScalarFieldContainer[str]
    total_tool_calls: int
    latency_ms: int
    def __init__(self, source_urls: _Optional[_Iterable[str]] = ..., total_tool_calls: _Optional[int] = ..., latency_ms: _Optional[int] = ...) -> None: ...

class TextChunkEvent(_message.Message):
    __slots__ = ("content",)
    CONTENT_FIELD_NUMBER: _ClassVar[int]
    content: str
    def __init__(self, content: _Optional[str] = ...) -> None: ...

class ThinkingChunkEvent(_message.Message):
    __slots__ = ("content",)
    CONTENT_FIELD_NUMBER: _ClassVar[int]
    content: str
    def __init__(self, content: _Optional[str] = ...) -> None: ...

class ToolStartEvent(_message.Message):
    __slots__ = ("call_id", "tool_name", "raw_input")
    CALL_ID_FIELD_NUMBER: _ClassVar[int]
    TOOL_NAME_FIELD_NUMBER: _ClassVar[int]
    RAW_INPUT_FIELD_NUMBER: _ClassVar[int]
    call_id: str
    tool_name: ToolName
    raw_input: str
    def __init__(self, call_id: _Optional[str] = ..., tool_name: _Optional[_Union[ToolName, str]] = ..., raw_input: _Optional[str] = ...) -> None: ...

class ToolEndEvent(_message.Message):
    __slots__ = ("call_id", "tool_name", "success", "error_detail")
    CALL_ID_FIELD_NUMBER: _ClassVar[int]
    TOOL_NAME_FIELD_NUMBER: _ClassVar[int]
    SUCCESS_FIELD_NUMBER: _ClassVar[int]
    ERROR_DETAIL_FIELD_NUMBER: _ClassVar[int]
    call_id: str
    tool_name: ToolName
    success: bool
    error_detail: str
    def __init__(self, call_id: _Optional[str] = ..., tool_name: _Optional[_Union[ToolName, str]] = ..., success: bool = ..., error_detail: _Optional[str] = ...) -> None: ...

class ErrorEvent(_message.Message):
    __slots__ = ("code", "message")
    CODE_FIELD_NUMBER: _ClassVar[int]
    MESSAGE_FIELD_NUMBER: _ClassVar[int]
    code: str
    message: str
    def __init__(self, code: _Optional[str] = ..., message: _Optional[str] = ...) -> None: ...

class CompletionEvent(_message.Message):
    __slots__ = ("full_text", "metadata")
    FULL_TEXT_FIELD_NUMBER: _ClassVar[int]
    METADATA_FIELD_NUMBER: _ClassVar[int]
    full_text: str
    metadata: AgentMetadata
    def __init__(self, full_text: _Optional[str] = ..., metadata: _Optional[_Union[AgentMetadata, _Mapping]] = ...) -> None: ...

class FollowUpSuggestionsEvent(_message.Message):
    __slots__ = ("suggestions",)
    SUGGESTIONS_FIELD_NUMBER: _ClassVar[int]
    suggestions: _containers.RepeatedScalarFieldContainer[str]
    def __init__(self, suggestions: _Optional[_Iterable[str]] = ...) -> None: ...

class StreamEvent(_message.Message):
    __slots__ = ("text_chunk", "tool_start", "tool_end", "thinking", "error", "completion", "follow_up_suggestions")
    TEXT_CHUNK_FIELD_NUMBER: _ClassVar[int]
    TOOL_START_FIELD_NUMBER: _ClassVar[int]
    TOOL_END_FIELD_NUMBER: _ClassVar[int]
    THINKING_FIELD_NUMBER: _ClassVar[int]
    ERROR_FIELD_NUMBER: _ClassVar[int]
    COMPLETION_FIELD_NUMBER: _ClassVar[int]
    FOLLOW_UP_SUGGESTIONS_FIELD_NUMBER: _ClassVar[int]
    text_chunk: TextChunkEvent
    tool_start: ToolStartEvent
    tool_end: ToolEndEvent
    thinking: ThinkingChunkEvent
    error: ErrorEvent
    completion: CompletionEvent
    follow_up_suggestions: FollowUpSuggestionsEvent
    def __init__(self, text_chunk: _Optional[_Union[TextChunkEvent, _Mapping]] = ..., tool_start: _Optional[_Union[ToolStartEvent, _Mapping]] = ..., tool_end: _Optional[_Union[ToolEndEvent, _Mapping]] = ..., thinking: _Optional[_Union[ThinkingChunkEvent, _Mapping]] = ..., error: _Optional[_Union[ErrorEvent, _Mapping]] = ..., completion: _Optional[_Union[CompletionEvent, _Mapping]] = ..., follow_up_suggestions: _Optional[_Union[FollowUpSuggestionsEvent, _Mapping]] = ...) -> None: ...
