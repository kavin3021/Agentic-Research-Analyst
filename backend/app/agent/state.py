from typing import TypedDict, Optional, Annotated
import operator


class AgentState(TypedDict):
    # Input
    query: str
    session_id: str
    tools_enabled: list[str]
    enable_thinking: bool

    # Claude thinking trace
    thinking_content: Optional[str]
    thinking_tokens: int

    # Tool results (accumulated)
    tool_results: Annotated[list[dict], operator.add]
    tools_used: Annotated[list[str], operator.add]

    # Final output
    final_answer: str
    sources: list[dict]

    # Control
    should_use_tools: bool
    iteration_count: int
    error: Optional[str]
