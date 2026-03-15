from pydantic import BaseModel, Field
from typing import Optional
from enum import Enum


class MessageRole(str, Enum):
    USER = "user"
    ASSISTANT = "assistant"


class ChatMessage(BaseModel):
    role: MessageRole
    content: str


class ChatRequest(BaseModel):
    query: str = Field(..., min_length=1, max_length=2000)
    session_id: str = Field(default="default")
    enable_thinking: bool = Field(default=True)
    tools_enabled: list[str] = Field(default=["rag", "web_search", "sql"])


class Source(BaseModel):
    tool: str
    content: str
    metadata: dict = {}


class ThinkingBlock(BaseModel):
    content: str
    token_count: int = 0


class ChatResponse(BaseModel):
    answer: str
    sources: list[Source] = []
    thinking: Optional[ThinkingBlock] = None
    tools_used: list[str] = []
    session_id: str


class UploadResponse(BaseModel):
    filename: str
    chunks_stored: int
    collection: str
    message: str


class HealthResponse(BaseModel):
    status: str
    version: str = "1.0.0"
    components: dict


# MCP Schemas
class MCPToolCall(BaseModel):
    name: str
    arguments: dict


class MCPRequest(BaseModel):
    jsonrpc: str = "2.0"
    id: Optional[str | int] = None
    method: str
    params: Optional[dict] = None


class MCPResponse(BaseModel):
    jsonrpc: str = "2.0"
    id: Optional[str | int] = None
    result: Optional[dict] = None
    error: Optional[dict] = None
