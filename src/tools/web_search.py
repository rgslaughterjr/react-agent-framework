"""Web search tool using Serper API."""

import urllib.request
import urllib.parse
import json
from typing import Optional, Dict, Any, List
from .registry import register_tool


class SerperSearcher:
    """Web search using Serper API."""

    def __init__(self, api_key: Optional[str] = None):
        """
        Initialize Serper searcher.

        Args:
            api_key: Serper API key. If None, will be set later.
        """
        self.api_key = api_key
        self.base_url = "https://google.serper.dev/search"

    def set_api_key(self, api_key: str) -> None:
        """
        Set the API key.

        Args:
            api_key: Serper API key.
        """
        self.api_key = api_key

    def search(self, query: str, num_results: int = 5) -> str:
        """
        Search the web using Serper API.

        Args:
            query: Search query.
            num_results: Number of results to return (max 10).

        Returns:
            Formatted search results.

        Raises:
            ValueError: If API key is not set.
            Exception: If search fails.
        """
        if not self.api_key:
            return "Error: Serper API key not configured. Please set SERPER_API_KEY in your .env file."

        try:
            # Prepare request data
            data = json.dumps({
                "q": query,
                "num": min(num_results, 10)
            }).encode('utf-8')

            # Make request
            req = urllib.request.Request(
                self.base_url,
                data=data,
                headers={
                    "X-API-KEY": self.api_key,
                    "Content-Type": "application/json"
                }
            )

            with urllib.request.urlopen(req, timeout=15) as response:
                result = json.loads(response.read().decode())

            return self._format_results(result, query)

        except urllib.error.HTTPError as e:
            if e.code == 401:
                return "Error: Invalid Serper API key. Please check your SERPER_API_KEY."
            elif e.code == 429:
                return "Error: Rate limit exceeded for Serper API. Please try again later."
            return f"HTTP Error: {e.code} - {e.reason}"
        except urllib.error.URLError as e:
            return f"URL Error: {e.reason}"
        except json.JSONDecodeError:
            return "Error: Failed to parse Serper API response"
        except Exception as e:
            return f"Error performing web search: {str(e)}"

    def _format_results(self, result: Dict[str, Any], query: str) -> str:
        """
        Format search results into readable text.

        Args:
            result: Raw API response.
            query: Original search query.

        Returns:
            Formatted results string.
        """
        lines = [f"Web search results for '{query}':", "=" * 60, ""]

        # Knowledge graph (if available)
        if "knowledgeGraph" in result:
            kg = result["knowledgeGraph"]
            lines.append("Knowledge Graph:")
            if "title" in kg:
                lines.append(f"  Title: {kg['title']}")
            if "description" in kg:
                lines.append(f"  Description: {kg['description']}")
            if "type" in kg:
                lines.append(f"  Type: {kg['type']}")
            lines.append("")

        # Answer box (if available)
        if "answerBox" in result:
            ab = result["answerBox"]
            lines.append("Answer:")
            if "answer" in ab:
                lines.append(f"  {ab['answer']}")
            elif "snippet" in ab:
                lines.append(f"  {ab['snippet']}")
            lines.append("")

        # Organic results
        organic = result.get("organic", [])
        if organic:
            lines.append("Top Results:")
            for i, item in enumerate(organic[:5], 1):
                title = item.get("title", "No title")
                snippet = item.get("snippet", "No description")
                link = item.get("link", "")

                lines.append(f"\n{i}. {title}")
                lines.append(f"   {snippet}")
                lines.append(f"   URL: {link}")
        else:
            lines.append("No results found.")

        return "\n".join(lines)


# Global searcher instance
_searcher = SerperSearcher()


def initialize_web_search(api_key: str) -> None:
    """
    Initialize web search with API key.

    Args:
        api_key: Serper API key.
    """
    _searcher.set_api_key(api_key)


@register_tool(
    name="web_search",
    description="Search the web using Google via Serper API. Returns current information, news, and web pages. "
                "Best for recent events, current information, real-time data, and topics not well covered in Wikipedia. "
                "Example queries: 'latest AI news', 'weather in London', 'stock price AAPL'",
    parameters={
        "query": {
            "type": "string",
            "description": "The search query to look up on the web"
        }
    }
)
def web_search(query: str) -> str:
    """
    Search the web and return results.

    Args:
        query: Search query.

    Returns:
        Formatted search results or error message.

    Examples:
        >>> web_search("latest Python news")
        "Web search results for 'latest Python news':..."
    """
    if not query or not query.strip():
        return "Error: Query cannot be empty"

    return _searcher.search(query.strip())
