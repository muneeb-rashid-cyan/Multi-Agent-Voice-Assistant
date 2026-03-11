"""
Web search tool using DuckDuckGo Instant Answer API.
No API key required. Returns top results as plain text.
"""

import httpx
from agents import function_tool


_DDG_URL = "https://api.duckduckgo.com/"
_TIMEOUT = 10.0
_MAX_RESULTS = 5


@function_tool
async def web_search(query: str) -> str:
    """
    Search the web for current information about any topic.

    Args:
        query: The search query string.

    Returns:
        A plain-text summary of top search results.
    """
    params = {
        "q": query,
        "format": "json",
        "no_html": "1",
        "skip_disambig": "1",
    }

    async with httpx.AsyncClient(timeout=_TIMEOUT) as client:
        response = await client.get(_DDG_URL, params=params)
        response.raise_for_status()
        data = response.json()

    results: list[str] = []

    # Abstract (best single answer)
    if data.get("Abstract"):
        results.append(f"Summary: {data['Abstract']}")

    # Related topics
    for topic in data.get("RelatedTopics", [])[:_MAX_RESULTS]:
        if isinstance(topic, dict) and topic.get("Text"):
            results.append(topic["Text"])

    # Answer (e.g. calculations, definitions)
    if data.get("Answer"):
        results.append(f"Answer: {data['Answer']}")

    if not results:
        return f"No results found for: {query}. Try rephrasing your search."

    return "\n\n".join(results)
