import os
import logging
import aiofiles
from fastapi import APIRouter, HTTPException, UploadFile, File, Depends
from fastapi.responses import StreamingResponse

from app.schemas import ChatRequest, ChatResponse, UploadResponse, HealthResponse, ThinkingBlock, Source
from app.agent.graph import get_agent
from app.db.vector_store import get_vector_store
from app.config import get_settings

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/api", tags=["API"])
settings = get_settings()


@router.get("/health", response_model=HealthResponse)
async def health():
    return HealthResponse(
        status="ok",
        components={
            "claude": "connected",
            "chromadb": "ready",
            "mcp_server": "running",
            "langsmith": "tracing" if settings.LANGCHAIN_TRACING_V2 else "off"
        }
    )


@router.post("/chat", response_model=ChatResponse)
async def chat(request: ChatRequest):
    """
    Main chat endpoint. Routes query through LangGraph agent:
    1. Claude extended thinking
    2. Parallel tool execution
    3. Synthesized grounded answer
    """
    try:
        agent = get_agent()

        initial_state = {
            "query": request.query,
            "session_id": request.session_id,
            "tools_enabled": request.tools_enabled,
            "enable_thinking": request.enable_thinking,
            "thinking_content": None,
            "thinking_tokens": 0,
            "tool_results": [],
            "tools_used": [],
            "final_answer": "",
            "sources": [],
            "should_use_tools": False,
            "iteration_count": 0,
            "error": None
        }

        result = await agent.ainvoke(initial_state)

        if result.get("error"):
            raise HTTPException(status_code=500, detail=result["error"])

        thinking = None
        if result.get("thinking_content"):
            thinking = ThinkingBlock(
                content=result["thinking_content"],
                token_count=result.get("thinking_tokens", 0)
            )

        sources = [Source(**s) for s in result.get("sources", [])]

        # Log to DB
        from app.tools.sql_tool import _get_connection
        try:
            conn = _get_connection()
            conn.execute(
                "INSERT INTO research_sessions (session_id, query, answer_summary, tools_used) VALUES (?,?,?,?)",
                (request.session_id, request.query, result["final_answer"][:300],
                 ",".join(result.get("tools_used", [])))
            )
            conn.commit()
            conn.close()
        except Exception:
            pass

        return ChatResponse(
            answer=result["final_answer"],
            sources=sources,
            thinking=thinking,
            tools_used=result.get("tools_used", []),
            session_id=request.session_id
        )

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Chat error: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/upload", response_model=UploadResponse)
async def upload_document(file: UploadFile = File(...)):
    """
    Upload a PDF or text document for RAG ingestion.
    Chunks and embeds the content into ChromaDB.
    """
    os.makedirs(settings.UPLOAD_DIR, exist_ok=True)

    allowed = {".pdf", ".txt", ".md", ".csv"}
    ext = os.path.splitext(file.filename)[1].lower()
    if ext not in allowed:
        raise HTTPException(status_code=400, detail=f"File type {ext} not supported. Use: {allowed}")

    file_path = os.path.join(settings.UPLOAD_DIR, file.filename)
    async with aiofiles.open(file_path, "wb") as f:
        content = await file.read()
        await f.write(content)

    # Extract text
    text = ""
    if ext == ".pdf":
        try:
            import pdfplumber
            with pdfplumber.open(file_path) as pdf:
                text = "\n".join(page.extract_text() or "" for page in pdf.pages)
        except ImportError:
            text = content.decode("utf-8", errors="ignore")
    else:
        text = content.decode("utf-8", errors="ignore")

    if not text.strip():
        raise HTTPException(status_code=400, detail="Could not extract text from file")

    vs = get_vector_store()
    chunks_count = vs.ingest_text(text=text, filename=file.filename)

    # Log to DB
    from app.tools.sql_tool import _get_connection
    try:
        conn = _get_connection()
        conn.execute(
            "INSERT INTO documents (filename, file_type, chunks_count) VALUES (?,?,?)",
            (file.filename, ext, chunks_count)
        )
        conn.commit()
        conn.close()
    except Exception:
        pass

    return UploadResponse(
        filename=file.filename,
        chunks_stored=chunks_count,
        collection="documents",
        message=f"Successfully ingested {chunks_count} chunks from {file.filename}"
    )


@router.get("/sessions/{session_id}")
async def get_session_history(session_id: str):
    from app.tools.sql_tool import sql_query
    result = await sql_query(
        f"SELECT query, answer_summary, tools_used, created_at FROM research_sessions "
        f"WHERE session_id = '{session_id}' ORDER BY created_at DESC LIMIT 20"
    )
    return result


@router.get("/documents")
async def list_documents():
    from app.tools.sql_tool import sql_query
    return await sql_query("SELECT filename, file_type, chunks_count, uploaded_at FROM documents ORDER BY uploaded_at DESC")
