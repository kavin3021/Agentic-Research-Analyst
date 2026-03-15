"""
LangGraph Agent with:
- Claude Extended Thinking (reasons before acting)
- Parallel Tool Use (fires multiple tools simultaneously)
- MCP-compatible tool definitions
"""

import asyncio
import json
import logging
from typing import Literal

import anthropic
from langgraph.graph import StateGraph, END, START

from app.agent.state import AgentState
from app.config import get_settings
from app.tools.rag_tool import rag_search, RAG_TOOL_DEFINITION
from app.tools.web_search_tool import web_search, WEB_SEARCH_TOOL_DEFINITION
from app.tools.sql_tool import sql_query, SQL_TOOL_DEFINITION

logger = logging.getLogger(__name__)
settings = get_settings()

# ── Tool registry ──────────────────────────────────────────────────────────────
TOOL_REGISTRY = {
    "rag_search": rag_search,
    "web_search": web_search,
    "sql_query": sql_query,
}

ALL_TOOL_DEFINITIONS = [
    RAG_TOOL_DEFINITION,
    WEB_SEARCH_TOOL_DEFINITION,
    SQL_TOOL_DEFINITION,
]

SYSTEM_PROMPT = """You are an expert research analyst with access to three powerful tools:

1. **rag_search** — Search through uploaded documents, PDFs, reports (internal knowledge)
2. **web_search** — Search the live internet for current data and news
3. **sql_query** — Query structured database records

Your behavior:
- Use extended thinking to reason about WHICH tools to call and WHY before calling them
- When a question can be answered by MULTIPLE tools, call them IN PARALLEL (simultaneously)
- Always cite your sources: mention which tool provided which information
- If internal documents and web results conflict, highlight the discrepancy
- Be precise, concise, and analytical in your final answer
- Format answers with clear sections when multiple sources are used

Available SQL tables: research_sessions, documents, market_data
"""


# ── Node: Claude reasoning + tool decision ─────────────────────────────────────
async def claude_reasoning_node(state: AgentState) -> dict:
    """
    Claude uses Extended Thinking to reason about the query,
    then decides which tools to call (with parallel tool use).
    """
    client = anthropic.AsyncAnthropic(api_key=settings.ANTHROPIC_API_KEY)

    # Filter tools based on what's enabled
    enabled_tools = state.get("tools_enabled", ["rag", "web_search", "sql"])
    tool_map = {"rag": "rag_search", "web_search": "web_search", "sql": "sql_query"}
    active_tools = [
        t for t in ALL_TOOL_DEFINITIONS
        if t["name"] in [tool_map.get(e, e) for e in enabled_tools]
    ]

    try:
        response = await client.messages.create(
            model=settings.CLAUDE_MODEL,
            max_tokens=settings.MAX_RESPONSE_TOKENS + settings.MAX_THINKING_TOKENS,
            thinking={
                "type": "enabled",
                "budget_tokens": settings.MAX_THINKING_TOKENS
            } if state.get("enable_thinking", True) else {"type": "disabled"},
            system=SYSTEM_PROMPT,
            tools=active_tools,
            messages=[{"role": "user", "content": state["query"]}]
        )

        # Extract thinking block
        thinking_content = ""
        thinking_tokens = 0
        tool_calls = []
        text_content = ""

        for block in response.content:
            if block.type == "thinking":
                thinking_content = block.thinking
                thinking_tokens = getattr(block, "thinking_tokens", 0)
            elif block.type == "tool_use":
                tool_calls.append({"id": block.id, "name": block.name, "input": block.input})
            elif block.type == "text":
                text_content = block.text

        return {
            "thinking_content": thinking_content,
            "thinking_tokens": thinking_tokens,
            "_tool_calls": tool_calls,  # temp key for routing
            "_direct_answer": text_content,
            "should_use_tools": len(tool_calls) > 0,
            "iteration_count": state.get("iteration_count", 0) + 1
        }

    except Exception as e:
        logger.error(f"Claude reasoning error: {e}")
        return {
            "error": str(e),
            "should_use_tools": False,
            "_direct_answer": f"I encountered an error while processing your query: {e}"
        }


# ── Node: Parallel tool execution ──────────────────────────────────────────────
async def parallel_tool_executor(state: AgentState) -> dict:
    """
    Executes all tool calls IN PARALLEL using asyncio.gather().
    This is the key performance feature — not sequential, not one-by-one.
    """
    tool_calls = state.get("_tool_calls", [])
    if not tool_calls:
        return {"tool_results": [], "tools_used": []}

    async def execute_single_tool(call: dict) -> dict:
        tool_name = call["name"]
        tool_input = call["input"]
        tool_id = call["id"]

        if tool_name not in TOOL_REGISTRY:
            return {"tool_id": tool_id, "tool_name": tool_name, "error": "Tool not found", "result": {}}

        try:
            result = await TOOL_REGISTRY[tool_name](**tool_input)
            logger.info(f"Tool [{tool_name}] executed successfully")
            return {"tool_id": tool_id, "tool_name": tool_name, "result": result, "input": tool_input}
        except Exception as e:
            logger.error(f"Tool [{tool_name}] failed: {e}")
            return {"tool_id": tool_id, "tool_name": tool_name, "error": str(e), "result": {}}

    # 🔑 Key: All tools fire AT THE SAME TIME
    results = await asyncio.gather(*[execute_single_tool(c) for c in tool_calls])

    tools_used = list({r["tool_name"] for r in results})
    logger.info(f"Parallel execution complete. Tools used: {tools_used}")

    return {
        "tool_results": list(results),
        "tools_used": tools_used,
        "_tool_calls": []
    }


# ── Node: Final synthesis ───────────────────────────────────────────────────────
async def synthesizer_node(state: AgentState) -> dict:
    """
    Claude synthesizes all tool results into a final grounded answer.
    """
    tool_results = state.get("tool_results", [])
    direct_answer = state.get("_direct_answer", "")

    # If Claude answered directly (no tools needed)
    if not tool_results and direct_answer:
        return {"final_answer": direct_answer, "sources": []}

    # Build synthesis prompt
    results_text = ""
    sources = []

    for r in tool_results:
        tool_name = r.get("tool_name", "unknown")
        result_data = r.get("result", {})
        results_text += f"\n\n### Results from {tool_name}:\n"
        results_text += json.dumps(result_data, indent=2)

        # Build source citations
        if tool_name == "rag_search" and result_data.get("results"):
            for item in result_data["results"]:
                sources.append({
                    "tool": "Document",
                    "content": item["content"][:200] + "...",
                    "metadata": {"source": item.get("source"), "score": item.get("relevance_score")}
                })
        elif tool_name == "web_search" and result_data.get("results"):
            for item in result_data["results"][:3]:
                sources.append({
                    "tool": "Web Search",
                    "content": item.get("content", "")[:200] + "...",
                    "metadata": {"url": item.get("url"), "title": item.get("title")}
                })
        elif tool_name == "sql_query" and result_data.get("success"):
            sources.append({
                "tool": "Database",
                "content": f"SQL Query returned {result_data.get('row_count', 0)} rows",
                "metadata": {"query": result_data.get("query")}
            })

    client = anthropic.AsyncAnthropic(api_key=settings.ANTHROPIC_API_KEY)

    synthesis_prompt = f"""Original question: {state['query']}

Tool results collected:{results_text}

Based on ALL the above tool results, provide a comprehensive, well-structured answer.
- Cite which source (document/web/database) supports each claim
- If sources disagree, highlight the discrepancy
- Use markdown formatting for clarity
- End with a brief "Sources used:" summary"""

    try:
        response = await client.messages.create(
            model=settings.CLAUDE_MODEL,
            max_tokens=2000,
            messages=[{"role": "user", "content": synthesis_prompt}]
        )
        final_answer = response.content[0].text
    except Exception as e:
        final_answer = f"Tool results collected but synthesis failed: {e}\n\nRaw results: {results_text}"

    return {"final_answer": final_answer, "sources": sources}


# ── Routing function ────────────────────────────────────────────────────────────
def route_after_reasoning(state: AgentState) -> Literal["parallel_tools", "synthesize"]:
    if state.get("should_use_tools") and state.get("_tool_calls"):
        return "parallel_tools"
    return "synthesize"


# ── Build Graph ─────────────────────────────────────────────────────────────────
def build_agent_graph():
    graph = StateGraph(AgentState)

    graph.add_node("claude_reasoning", claude_reasoning_node)
    graph.add_node("parallel_tools", parallel_tool_executor)
    graph.add_node("synthesize", synthesizer_node)

    graph.add_edge(START, "claude_reasoning")
    graph.add_conditional_edges(
        "claude_reasoning",
        route_after_reasoning,
        {"parallel_tools": "parallel_tools", "synthesize": "synthesize"}
    )
    graph.add_edge("parallel_tools", "synthesize")
    graph.add_edge("synthesize", END)

    return graph.compile()


# Singleton compiled graph
_agent = None


def get_agent():
    global _agent
    if _agent is None:
        _agent = build_agent_graph()
    return _agent
