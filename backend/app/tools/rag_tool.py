import logging
from app.db.vector_store import get_vector_store

logger = logging.getLogger(__name__)


async def rag_search(query: str, collection: str = "documents", top_k: int = 5) -> dict:
    """
    Search ingested documents using semantic similarity.
    Returns relevant chunks with source citations.
    """
    try:
        vs = get_vector_store()
        results = vs.search(query=query, collection_name=collection, top_k=top_k)

        if not results:
            return {
                "found": False,
                "results": [],
                "message": "No relevant documents found. Try uploading documents first."
            }

        formatted = []
        for r in results:
            formatted.append({
                "content": r["content"],
                "source": r["source"],
                "relevance_score": round(r["score"], 3)
            })

        return {
            "found": True,
            "results": formatted,
            "total_found": len(formatted),
            "query": query
        }

    except Exception as e:
        logger.error(f"RAG search failed: {e}")
        return {"found": False, "results": [], "error": str(e)}


# Tool definition for Claude / LangChain
RAG_TOOL_DEFINITION = {
    "name": "rag_search",
    "description": (
        "Search through uploaded documents, PDFs, and reports using semantic similarity. "
        "Use this when the user's question might be answered by documents they have uploaded. "
        "Returns relevant text chunks with source file names."
    ),
    "input_schema": {
        "type": "object",
        "properties": {
            "query": {
                "type": "string",
                "description": "The search query to find relevant document sections"
            },
            "top_k": {
                "type": "integer",
                "description": "Number of results to return (default: 5)",
                "default": 5
            }
        },
        "required": ["query"]
    }
}
