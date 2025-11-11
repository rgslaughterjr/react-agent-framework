"""Wikipedia search tool for retrieving information."""

import urllib.parse
import urllib.request
import json
from typing import Optional
from .registry import register_tool


class WikipediaSearcher:
    """Wikipedia search functionality."""

    def __init__(self):
        """Initialize Wikipedia searcher."""
        self.base_url = "https://en.wikipedia.org/w/api.php"
        self.user_agent = "AgentFramework/1.0 (Educational Project)"

    def search(self, query: str, sentences: int = 3) -> str:
        """
        Search Wikipedia and return a summary.

        Args:
            query: Search query.
            sentences: Number of sentences to return in summary.

        Returns:
            Summary text from Wikipedia.

        Raises:
            Exception: If search fails.
        """
        try:
            # URL encode the query
            encoded_query = urllib.parse.quote(query)

            # Build API URL for summary
            params = {
                "action": "query",
                "format": "json",
                "prop": "extracts",
                "exintro": True,
                "explaintext": True,
                "exsentences": sentences,
                "titles": query,
                "redirects": 1
            }

            url = f"{self.base_url}?{urllib.parse.urlencode(params)}"

            # Make request
            req = urllib.request.Request(
                url,
                headers={"User-Agent": self.user_agent}
            )

            with urllib.request.urlopen(req, timeout=10) as response:
                data = json.loads(response.read().decode())

            # Extract page content
            pages = data.get("query", {}).get("pages", {})

            if not pages:
                return f"No Wikipedia results found for '{query}'"

            # Get the first (and usually only) page
            page = next(iter(pages.values()))

            # Check if page was not found
            if "missing" in page:
                return f"No Wikipedia page found for '{query}'. The page may not exist."

            # Get extract
            extract = page.get("extract", "")

            if not extract:
                return f"Wikipedia page '{query}' found but has no content summary available."

            return extract.strip()

        except urllib.error.HTTPError as e:
            return f"HTTP Error: {e.code} - {e.reason}"
        except urllib.error.URLError as e:
            return f"URL Error: {e.reason}"
        except json.JSONDecodeError:
            return "Error: Failed to parse Wikipedia response"
        except Exception as e:
            return f"Error searching Wikipedia: {str(e)}"

    def get_page_url(self, query: str) -> str:
        """
        Get the URL for a Wikipedia page.

        Args:
            query: Page title.

        Returns:
            URL to the Wikipedia page.
        """
        encoded_query = urllib.parse.quote(query.replace(" ", "_"))
        return f"https://en.wikipedia.org/wiki/{encoded_query}"


# Global searcher instance
_searcher = WikipediaSearcher()


@register_tool(
    name="wikipedia",
    description="Search Wikipedia for information on a topic. Returns a concise summary from Wikipedia. "
                "Best for factual information about people, places, events, concepts, etc. "
                "Example queries: 'Python programming language', 'Albert Einstein', 'World War II'",
    parameters={
        "query": {
            "type": "string",
            "description": "The topic or term to search for on Wikipedia"
        }
    }
)
def wikipedia(query: str) -> str:
    """
    Search Wikipedia and return a summary.

    Args:
        query: Topic to search for.

    Returns:
        Summary from Wikipedia or error message.

    Examples:
        >>> wikipedia("Python programming")
        "Python is a high-level, general-purpose programming language..."
    """
    if not query or not query.strip():
        return "Error: Query cannot be empty"

    result = _searcher.search(query.strip())

    # Add source URL
    url = _searcher.get_page_url(query.strip())
    return f"{result}\n\nSource: {url}"
