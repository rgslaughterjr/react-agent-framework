"""Tests for tool functionality."""

import pytest
from unittest.mock import Mock, patch, MagicMock
import json

from src.tools.registry import ToolRegistry, Tool
from src.tools.calculator import calculator, SafeEvaluator
from src.tools.wikipedia import wikipedia, WikipediaSearcher
from src.tools.web_search import web_search, SerperSearcher, initialize_web_search


class TestToolRegistry:
    """Tests for ToolRegistry."""

    def test_register_tool_decorator(self):
        """Test registering a tool with decorator."""
        registry = ToolRegistry()

        @registry.register(
            name="test_tool",
            description="A test tool",
            parameters={"param": {"type": "string", "description": "Test param"}}
        )
        def test_func(param: str) -> str:
            return f"Result: {param}"

        assert "test_tool" in registry.get_all_tools()
        tool = registry.get_tool("test_tool")
        assert tool.name == "test_tool"
        assert tool.description == "A test tool"

    def test_register_tool_direct(self):
        """Test registering a tool directly."""
        registry = ToolRegistry()

        def my_func(x: str) -> str:
            return x.upper()

        tool = Tool(
            name="uppercase",
            description="Converts to uppercase",
            function=my_func,
            parameters={"x": {"type": "string"}}
        )

        registry.register_tool(tool)
        assert "uppercase" in registry.get_all_tools()

    def test_get_tool(self):
        """Test retrieving a tool."""
        registry = ToolRegistry()

        @registry.register(
            name="my_tool",
            description="Test",
            parameters={}
        )
        def func() -> str:
            return "test"

        tool = registry.get_tool("my_tool")
        assert tool is not None
        assert tool.name == "my_tool"

        missing = registry.get_tool("nonexistent")
        assert missing is None

    def test_execute_tool(self):
        """Test executing a tool."""
        registry = ToolRegistry()

        @registry.register(
            name="add",
            description="Adds numbers",
            parameters={"a": {"type": "number"}, "b": {"type": "number"}}
        )
        def add(a: int, b: int) -> str:
            return str(a + b)

        result = registry.execute_tool("add", a=5, b=3)
        assert result == "8"

    def test_execute_nonexistent_tool(self):
        """Test executing a nonexistent tool raises error."""
        registry = ToolRegistry()

        with pytest.raises(ValueError, match="not found"):
            registry.execute_tool("nonexistent")

    def test_get_tools_for_anthropic(self):
        """Test converting tools to Anthropic format."""
        registry = ToolRegistry()

        @registry.register(
            name="test",
            description="Test tool",
            parameters={"x": {"type": "string", "description": "Input"}}
        )
        def func(x: str) -> str:
            return x

        tools = registry.get_tools_for_anthropic()
        assert len(tools) == 1
        assert tools[0]["name"] == "test"
        assert tools[0]["description"] == "Test tool"
        assert "input_schema" in tools[0]

    def test_list_tools(self):
        """Test listing tools."""
        registry = ToolRegistry()

        @registry.register(
            name="tool1",
            description="First tool",
            parameters={}
        )
        def func1() -> str:
            return "1"

        listing = registry.list_tools()
        assert "tool1" in listing
        assert "First tool" in listing

    def test_clear_registry(self):
        """Test clearing the registry."""
        registry = ToolRegistry()

        @registry.register(name="test", description="Test", parameters={})
        def func() -> str:
            return "test"

        assert len(registry.get_all_tools()) == 1
        registry.clear()
        assert len(registry.get_all_tools()) == 0


class TestCalculator:
    """Tests for calculator tool."""

    def test_basic_arithmetic(self):
        """Test basic arithmetic operations."""
        assert calculator("2 + 2") == "4"
        assert calculator("10 - 5") == "5"
        assert calculator("3 * 4") == "12"
        assert calculator("15 / 3") == "5"

    def test_complex_expression(self):
        """Test complex mathematical expression."""
        result = calculator("(2 + 3) * 4 - 1")
        assert result == "19"

    def test_functions(self):
        """Test mathematical functions."""
        assert calculator("sqrt(16)") == "4"
        assert calculator("abs(-5)") == "5"
        assert calculator("max(1, 5, 3)") == "5"
        assert calculator("min(1, 5, 3)") == "1"

    def test_constants(self):
        """Test mathematical constants."""
        result = calculator("pi")
        assert "3.14" in result

        result = calculator("e")
        assert "2.71" in result

    def test_power_operation(self):
        """Test power/exponentiation."""
        assert calculator("2 ** 3") == "8"
        assert calculator("pow(2, 3)") == "8"

    def test_division_by_zero(self):
        """Test division by zero handling."""
        result = calculator("1 / 0")
        assert "Error" in result
        assert "zero" in result.lower()

    def test_invalid_syntax(self):
        """Test invalid syntax handling."""
        result = calculator("2 +* 3")
        assert "Error" in result

    def test_invalid_function(self):
        """Test invalid function handling."""
        result = calculator("evil_function()")
        assert "Error" in result

    def test_safe_evaluator_disallows_imports(self):
        """Test that imports are not allowed."""
        evaluator = SafeEvaluator()
        with pytest.raises(ValueError):
            evaluator.evaluate("__import__('os')")

    def test_safe_evaluator_disallows_variables(self):
        """Test that undefined variables are not allowed."""
        evaluator = SafeEvaluator()
        with pytest.raises(ValueError):
            evaluator.evaluate("x + 1")


class TestWikipedia:
    """Tests for Wikipedia tool."""

    @patch('urllib.request.urlopen')
    def test_successful_search(self, mock_urlopen):
        """Test successful Wikipedia search."""
        mock_response = MagicMock()
        mock_response.read.return_value = json.dumps({
            "query": {
                "pages": {
                    "12345": {
                        "title": "Python",
                        "extract": "Python is a programming language."
                    }
                }
            }
        }).encode()
        mock_response.__enter__.return_value = mock_response
        mock_urlopen.return_value = mock_response

        result = wikipedia("Python programming")
        assert "Python is a programming language" in result
        assert "wikipedia.org" in result

    @patch('urllib.request.urlopen')
    def test_missing_page(self, mock_urlopen):
        """Test handling of missing Wikipedia page."""
        mock_response = MagicMock()
        mock_response.read.return_value = json.dumps({
            "query": {
                "pages": {
                    "-1": {
                        "missing": True
                    }
                }
            }
        }).encode()
        mock_response.__enter__.return_value = mock_response
        mock_urlopen.return_value = mock_response

        result = wikipedia("Nonexistent Page")
        assert "not found" in result.lower() or "no" in result.lower()

    def test_empty_query(self):
        """Test handling of empty query."""
        result = wikipedia("")
        assert "Error" in result
        assert "empty" in result.lower()

    @patch('urllib.request.urlopen')
    def test_network_error(self, mock_urlopen):
        """Test handling of network errors."""
        mock_urlopen.side_effect = Exception("Network error")

        result = wikipedia("Test")
        assert "Error" in result

    def test_wikipedia_url_generation(self):
        """Test URL generation for Wikipedia pages."""
        searcher = WikipediaSearcher()
        url = searcher.get_page_url("Python programming")
        assert "wikipedia.org/wiki/" in url
        assert "Python" in url


class TestWebSearch:
    """Tests for web search tool."""

    def test_no_api_key(self):
        """Test behavior when API key is not set."""
        searcher = SerperSearcher()
        result = searcher.search("test query")
        assert "Error" in result
        assert "API key" in result

    @patch('urllib.request.urlopen')
    def test_successful_search(self, mock_urlopen):
        """Test successful web search."""
        mock_response = MagicMock()
        mock_response.read.return_value = json.dumps({
            "organic": [
                {
                    "title": "Test Result",
                    "snippet": "This is a test result",
                    "link": "https://example.com"
                }
            ]
        }).encode()
        mock_response.__enter__.return_value = mock_response
        mock_urlopen.return_value = mock_response

        searcher = SerperSearcher(api_key="test_key")
        result = searcher.search("test query")

        assert "Test Result" in result
        assert "example.com" in result

    @patch('urllib.request.urlopen')
    def test_search_with_knowledge_graph(self, mock_urlopen):
        """Test search with knowledge graph result."""
        mock_response = MagicMock()
        mock_response.read.return_value = json.dumps({
            "knowledgeGraph": {
                "title": "Python",
                "description": "Programming language",
                "type": "Language"
            },
            "organic": []
        }).encode()
        mock_response.__enter__.return_value = mock_response
        mock_urlopen.return_value = mock_response

        searcher = SerperSearcher(api_key="test_key")
        result = searcher.search("Python")

        assert "Knowledge Graph" in result
        assert "Python" in result

    def test_empty_query(self):
        """Test handling of empty query."""
        result = web_search("")
        assert "Error" in result
        assert "empty" in result.lower()

    def test_initialize_web_search(self):
        """Test initializing web search with API key."""
        initialize_web_search("test_api_key")
        from src.tools.web_search import _searcher
        assert _searcher.api_key == "test_api_key"


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
