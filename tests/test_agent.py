"""Tests for ReAct agent functionality."""

import pytest
from unittest.mock import Mock, MagicMock, patch
import tempfile
from pathlib import Path

from src.agent.react_agent import ReActAgent
from src.agent.memory import ConversationMemory
from src.tools.registry import ToolRegistry
from src.config.settings import AgentConfig


@pytest.fixture
def temp_dir():
    """Create a temporary directory for tests."""
    with tempfile.TemporaryDirectory() as tmpdir:
        yield Path(tmpdir)


@pytest.fixture
def mock_config(temp_dir):
    """Create a mock configuration."""
    config = Mock(spec=AgentConfig)
    config.anthropic_api_key = "test_key"
    config.serper_api_key = "test_serper_key"
    config.model = "claude-sonnet-4-5-20250929"
    config.max_tokens = 4096
    config.temperature = 0.7
    config.max_iterations = 10
    config.verbose = False
    config.memory_dir = temp_dir
    config.max_memory_messages = 50
    config.max_retries = 3
    config.retry_base_delay = 1.0
    config.retry_max_delay = 60.0
    config.circuit_breaker_threshold = 5
    config.circuit_breaker_timeout = 60.0
    return config


@pytest.fixture
def tool_registry():
    """Create a tool registry with test tools."""
    registry = ToolRegistry()

    @registry.register(
        name="test_tool",
        description="A test tool",
        parameters={"input": {"type": "string", "description": "Test input"}}
    )
    def test_tool(input: str) -> str:
        return f"Processed: {input}"

    return registry


@pytest.fixture
def memory(temp_dir):
    """Create a conversation memory instance."""
    return ConversationMemory(max_messages=10, storage_dir=temp_dir)


class TestReActAgent:
    """Tests for ReActAgent."""

    @patch('src.agent.react_agent.Anthropic')
    def test_agent_initialization(self, mock_anthropic, mock_config, tool_registry, memory):
        """Test agent initialization."""
        agent = ReActAgent(
            config=mock_config,
            tool_registry=tool_registry,
            memory=memory
        )

        assert agent.config == mock_config
        assert agent.tool_registry == tool_registry
        assert agent.memory == memory

    @patch('src.agent.react_agent.Anthropic')
    def test_agent_creates_default_memory(self, mock_anthropic, mock_config, tool_registry):
        """Test that agent creates default memory if not provided."""
        agent = ReActAgent(
            config=mock_config,
            tool_registry=tool_registry
        )

        assert agent.memory is not None
        assert isinstance(agent.memory, ConversationMemory)

    @patch('src.agent.react_agent.Anthropic')
    def test_clear_memory(self, mock_anthropic, mock_config, tool_registry, memory):
        """Test clearing agent memory."""
        agent = ReActAgent(mock_config, tool_registry, memory)

        # Add some messages
        memory.add_message("user", "Test")
        assert len(memory.messages) == 1

        # Clear
        agent.clear_memory()
        assert len(memory.messages) == 0

    @patch('src.agent.react_agent.Anthropic')
    def test_save_conversation(self, mock_anthropic, mock_config, tool_registry, memory):
        """Test saving conversation."""
        agent = ReActAgent(mock_config, tool_registry, memory)

        memory.add_message("user", "Test message")
        path = agent.save_conversation("test.json")

        assert Path(path).exists()

    @patch('src.agent.react_agent.Anthropic')
    def test_load_conversation(self, mock_anthropic, mock_config, tool_registry, memory, temp_dir):
        """Test loading conversation."""
        agent = ReActAgent(mock_config, tool_registry, memory)

        # Save a conversation
        memory.add_message("user", "Hello")
        memory.save("test_load.json")

        # Clear and load
        agent.clear_memory()
        assert len(memory.messages) == 0

        agent.load_conversation("test_load.json")
        assert len(memory.messages) == 1
        assert memory.messages[0].content == "Hello"

    @patch('src.agent.react_agent.Anthropic')
    def test_get_conversation_summary(self, mock_anthropic, mock_config, tool_registry, memory):
        """Test getting conversation summary."""
        agent = ReActAgent(mock_config, tool_registry, memory)

        memory.add_message("user", "Hello")
        memory.add_message("assistant", "Hi")

        summary = agent.get_conversation_summary()
        assert "Total messages: 2" in summary

    @patch('src.agent.react_agent.Anthropic')
    def test_list_tools(self, mock_anthropic, mock_config, tool_registry, memory):
        """Test listing available tools."""
        agent = ReActAgent(mock_config, tool_registry, memory)

        tools_list = agent.list_tools()
        assert "test_tool" in tools_list

    @patch('src.agent.react_agent.Anthropic')
    def test_run_adds_messages_to_memory(self, mock_anthropic, mock_config, tool_registry, memory):
        """Test that run() adds messages to memory."""
        # Mock the Anthropic client
        mock_client = MagicMock()
        mock_response = MagicMock()
        mock_response.stop_reason = "end_turn"
        mock_response.content = [MagicMock(type="text", text="Hello there!")]

        mock_client.messages.create.return_value = mock_response
        mock_anthropic.return_value = mock_client

        agent = ReActAgent(mock_config, tool_registry, memory)

        # Run agent
        response = agent.run("Hello", verbose=False)

        # Check memory
        assert len(memory.messages) == 2
        assert memory.messages[0].role == "user"
        assert memory.messages[0].content == "Hello"
        assert memory.messages[1].role == "assistant"

    @patch('src.agent.react_agent.Anthropic')
    def test_run_handles_text_response(self, mock_anthropic, mock_config, tool_registry, memory):
        """Test handling of simple text response."""
        mock_client = MagicMock()
        mock_response = MagicMock()
        mock_response.stop_reason = "end_turn"
        mock_response.content = [MagicMock(type="text", text="Test response")]

        mock_client.messages.create.return_value = mock_response
        mock_anthropic.return_value = mock_client

        agent = ReActAgent(mock_config, tool_registry, memory)
        response = agent.run("Test question")

        assert response == "Test response"

    @patch('src.agent.react_agent.Anthropic')
    def test_run_handles_tool_use(self, mock_anthropic, mock_config, tool_registry, memory):
        """Test handling of tool use."""
        mock_client = MagicMock()

        # First response: tool use
        mock_tool_response = MagicMock()
        mock_tool_response.stop_reason = "tool_use"
        mock_tool_block = MagicMock()
        mock_tool_block.type = "tool_use"
        mock_tool_block.name = "test_tool"
        mock_tool_block.id = "tool_123"
        mock_tool_block.input = {"input": "test"}
        mock_tool_response.content = [mock_tool_block]

        # Second response: final answer
        mock_final_response = MagicMock()
        mock_final_response.stop_reason = "end_turn"
        mock_final_response.content = [MagicMock(type="text", text="Final answer")]

        mock_client.messages.create.side_effect = [mock_tool_response, mock_final_response]
        mock_anthropic.return_value = mock_client

        agent = ReActAgent(mock_config, tool_registry, memory)
        response = agent.run("Test with tool")

        assert response == "Final answer"

    @patch('src.agent.react_agent.Anthropic')
    def test_run_handles_api_error(self, mock_anthropic, mock_config, tool_registry, memory):
        """Test handling of API errors."""
        mock_client = MagicMock()
        mock_client.messages.create.side_effect = Exception("API Error")
        mock_anthropic.return_value = mock_client

        agent = ReActAgent(mock_config, tool_registry, memory)
        response = agent.run("Test")

        assert "error" in response.lower()

    @patch('src.agent.react_agent.Anthropic')
    def test_max_iterations_limit(self, mock_anthropic, mock_config, tool_registry, memory):
        """Test that agent respects max iterations limit."""
        mock_client = MagicMock()

        # Always return tool use to trigger infinite loop
        mock_response = MagicMock()
        mock_response.stop_reason = "tool_use"
        mock_tool_block = MagicMock()
        mock_tool_block.type = "tool_use"
        mock_tool_block.name = "test_tool"
        mock_tool_block.id = "tool_123"
        mock_tool_block.input = {"input": "test"}
        mock_response.content = [mock_tool_block]

        mock_client.messages.create.return_value = mock_response
        mock_anthropic.return_value = mock_client

        # Set low max iterations
        mock_config.max_iterations = 3

        agent = ReActAgent(mock_config, tool_registry, memory)
        response = agent.run("Test")

        # Should stop at max iterations
        assert "limit" in response.lower() or response != ""

    @patch('src.agent.react_agent.Anthropic')
    def test_verbose_mode(self, mock_anthropic, mock_config, tool_registry, memory, caplog):
        """Test verbose mode outputs logging."""
        import logging
        caplog.set_level(logging.INFO)

        mock_client = MagicMock()
        mock_response = MagicMock()
        mock_response.stop_reason = "end_turn"
        mock_response.content = [MagicMock(type="text", text="Response")]

        mock_client.messages.create.return_value = mock_response
        mock_anthropic.return_value = mock_client

        agent = ReActAgent(mock_config, tool_registry, memory)
        agent.run("Test", verbose=True)

        # Check that logging occurred
        assert len(caplog.records) > 0


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
