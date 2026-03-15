"""
MCP (Model Context Protocol) Server Implementation
Exposes tools as MCP-compliant JSON-RPC endpoints.
Claude connects to this server as an MCP host.
Spec: https://spec.modelcontextprotocol.io
"""

import json
import logging
from fastapi import APIRouter, Request, Response
from fastapi.responses import StreamingResponse
import asyncio

from app.schemas import MCPRequest, MCPResponse
from app.tools.rag_tool import rag_search, RAG_TOOL_DEFINITION
from app.tools.web_search_tool import web_search, WEB_SEARCH_TOOL_DEFINITION
from app.tools.sql_tool import sql_query, SQL_TOOL_DEFINITION

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/mcp", tags=["MCP"])

# Tool registry
TOOLS = {
    "rag_search": rag_search,
    "web_search": web_search,
    "sql_query": sql_query,
}

TOOL_DEFINITIONS = [
    RAG_TOOL_DEFINITION,
    WEB_SEARCH_TOOL_DEFINITION,
    SQL_TOOL_DEFINITION,
]

SERVER_INFO = {
    "name": "agentic-research-analyst",
    "version": "1.0.0",
    "description": "MCP Tool Server: RAG + Web Search + SQL for Claude"
}


async def _handle_method(method: str, params: dict | None, req_id) -> MCPResponse:
    params = params or {}

    # ── initialize ────────────────────────────────────────────────
    if method == "initialize":
        return MCPResponse(
            id=req_id,
            result={
                "protocolVersion": "2024-11-05",
                "serverInfo": SERVER_INFO,
                "capabilities": {"tools": {"listChanged": False}}
            }
        )

    # ── tools/list ────────────────────────────────────────────────
    elif method == "tools/list":
        mcp_tools = []
        for t in TOOL_DEFINITIONS:
            mcp_tools.append({
                "name": t["name"],
                "description": t["description"],
                "inputSchema": t["input_schema"]
            })
        return MCPResponse(id=req_id, result={"tools": mcp_tools})

    # ── tools/call ────────────────────────────────────────────────
    elif method == "tools/call":
        tool_name = params.get("name")
        arguments = params.get("arguments", {})

        if tool_name not in TOOLS:
            return MCPResponse(
                id=req_id,
                error={"code": -32601, "message": f"Tool '{tool_name}' not found"}
            )

        try:
            result = await TOOLS[tool_name](**arguments)
            return MCPResponse(
                id=req_id,
                result={
                    "content": [{"type": "text", "text": json.dumps(result, indent=2)}],
                    "isError": False
                }
            )
        except Exception as e:
            logger.error(f"Tool call error [{tool_name}]: {e}")
            return MCPResponse(
                id=req_id,
                result={
                    "content": [{"type": "text", "text": str(e)}],
                    "isError": True
                }
            )

    # ── ping ─────────────────────────────────────────────────────
    elif method == "ping":
        return MCPResponse(id=req_id, result={})

    # ── unknown method ────────────────────────────────────────────
    else:
        return MCPResponse(
            id=req_id,
            error={"code": -32601, "message": f"Method not found: {method}"}
        )


@router.post("")
async def mcp_endpoint(request: Request):
    """Main MCP JSON-RPC endpoint."""
    try:
        body = await request.json()

        # Handle batch requests
        if isinstance(body, list):
            responses = []
            for req in body:
                mcp_req = MCPRequest(**req)
                resp = await _handle_method(mcp_req.method, mcp_req.params, mcp_req.id)
                if mcp_req.id is not None:
                    responses.append(resp.model_dump(exclude_none=True))
            return responses

        mcp_req = MCPRequest(**body)
        resp = await _handle_method(mcp_req.method, mcp_req.params, mcp_req.id)

        # Notifications (no id) get no response
        if mcp_req.id is None:
            return Response(status_code=204)

        return resp.model_dump(exclude_none=True)

    except Exception as e:
        logger.error(f"MCP endpoint error: {e}")
        return {"jsonrpc": "2.0", "id": None, "error": {"code": -32700, "message": str(e)}}


@router.get("/sse")
async def mcp_sse(request: Request):
    """
    SSE endpoint for MCP streaming transport.
    Claude Desktop and other MCP clients can connect here.
    """
    async def event_stream():
        yield f"data: {json.dumps({'type': 'connection', 'server': SERVER_INFO})}\n\n"
        # Keep connection alive
        while True:
            if await request.is_disconnected():
                break
            await asyncio.sleep(15)
            yield ": keepalive\n\n"

    return StreamingResponse(
        event_stream(),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"}
    )


@router.get("/health")
async def mcp_health():
    return {"status": "ok", "server": SERVER_INFO, "tools": [t["name"] for t in TOOL_DEFINITIONS]}
