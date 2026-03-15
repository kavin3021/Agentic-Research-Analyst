import logging
from tavily import AsyncTavilyClient
from app.config import get_settings

logger = logging.getLogger(__name__)
settings = get_settings()


async def web_search(query: str, max_results: int = 5, search_depth: str = "basic") -> dict:
    """
    Search the live web using Tavily API.
    Returns current information with URLs and snippets.
    """
    try:
        client = AsyncTavilyClient(api_key=settings.TAVILY_API_KEY)
        response = await client.search(
            query=query,
            max_results=max_results,
            search_depth=search_depth,
            include_answer=True,
            include_raw_content=False
        )

        results = []
        for r in response.get("results", []):
            results.append({
                "title": r.get("title", ""),
                "url": r.get("url", ""),
                "content": r.get("content", ""),
                "score": r.get("score", 0)
            })

        return {
            "found": True,
            "answer": response.get("answer", ""),
            "results": results,
            "total_found": len(results),
            "query": query
        }

    except Exception as e:
        logger.error(f"Web search failed: {e}")
        return {"found": False, "results": [], "error": str(e)}


WEB_SEARCH_TOOL_DEFINITION = {
    "name": "web_search",
    "description": (
        "Search the live internet for current information, news, trends, and real-time data. "
        "Use this for questions about recent events, current prices, latest news, "
        "or anything that requires up-to-date information beyond training data."
    ),
    "input_schema": {
        "type": "object",
        "properties": {
            "query": {
                "type": "string",
                "description": "The search query for finding current web information"
            },
            "max_results": {
                "type": "integer",
                "description": "Number of web results to return (default: 5)",
                "default": 5
            }
        },
        "required": ["query"]
    }
}
