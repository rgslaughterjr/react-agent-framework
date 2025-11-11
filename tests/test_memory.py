"""Tests for memory system."""

import pytest
import json
import tempfile
from pathlib import Path
from datetime import datetime

from src.agent.memory import (
    Message,
    ConversationMetadata,
    ConversationMemory
)


class TestMessage:
    """Tests for Message class."""

    def test_create_message(self):
        """Test creating a message."""
        msg = Message(role="user", content="Hello")
        assert msg.role == "user"
        assert msg.content == "Hello"
        assert msg.timestamp is not None

    def test_message_to_dict(self):
        """Test converting message to dictionary."""
        msg = Message(role="assistant", content="Hi there")
        data = msg.to_dict()

        assert data["role"] == "assistant"
        assert data["content"] == "Hi there"
        assert "timestamp" in data

    def test_message_from_dict(self):
        """Test creating message from dictionary."""
        data = {
            "role": "user",
            "content": "Test",
            "timestamp": "2024-01-01T12:00:00",
            "metadata": {}
        }

        msg = Message.from_dict(data)
        assert msg.role == "user"
        assert msg.content == "Test"

    def test_message_to_anthropic_format(self):
        """Test converting message to Anthropic format."""
        msg = Message(role="user", content="Hello")
        formatted = msg.to_anthropic_format()

        assert formatted["role"] == "user"
        assert formatted["content"] == "Hello"
        assert "timestamp" not in formatted
        assert "metadata" not in formatted


class TestConversationMetadata:
    """Tests for ConversationMetadata class."""

    def test_create_metadata(self):
        """Test creating metadata."""
        meta = ConversationMetadata(
            conversation_id="test_123",
            created_at="2024-01-01T12:00:00",
            updated_at="2024-01-01T12:30:00",
            message_count=5
        )

        assert meta.conversation_id == "test_123"
        assert meta.message_count == 5

    def test_metadata_to_dict(self):
        """Test converting metadata to dictionary."""
        meta = ConversationMetadata(
            conversation_id="test",
            created_at="2024-01-01T12:00:00",
            updated_at="2024-01-01T12:00:00",
            message_count=0
        )

        data = meta.to_dict()
        assert data["conversation_id"] == "test"
        assert data["message_count"] == 0

    def test_metadata_from_dict(self):
        """Test creating metadata from dictionary."""
        data = {
            "conversation_id": "test",
            "created_at": "2024-01-01T12:00:00",
            "updated_at": "2024-01-01T12:00:00",
            "message_count": 10,
            "title": "Test Conversation",
            "tags": ["test", "example"]
        }

        meta = ConversationMetadata.from_dict(data)
        assert meta.conversation_id == "test"
        assert meta.title == "Test Conversation"
        assert len(meta.tags) == 2


class TestConversationMemory:
    """Tests for ConversationMemory class."""

    @pytest.fixture
    def temp_dir(self):
        """Create a temporary directory for tests."""
        with tempfile.TemporaryDirectory() as tmpdir:
            yield Path(tmpdir)

    @pytest.fixture
    def memory(self, temp_dir):
        """Create a ConversationMemory instance."""
        return ConversationMemory(max_messages=10, storage_dir=temp_dir)

    def test_create_memory(self, temp_dir):
        """Test creating memory instance."""
        memory = ConversationMemory(max_messages=5, storage_dir=temp_dir)
        assert memory.max_messages == 5
        assert len(memory.messages) == 0

    def test_add_message(self, memory):
        """Test adding messages."""
        memory.add_message("user", "Hello")
        memory.add_message("assistant", "Hi there")

        assert len(memory.messages) == 2
        assert memory.messages[0].role == "user"
        assert memory.messages[1].role == "assistant"

    def test_invalid_role(self, memory):
        """Test that invalid role raises error."""
        with pytest.raises(ValueError, match="Invalid role"):
            memory.add_message("invalid_role", "test")

    def test_get_messages(self, memory):
        """Test getting messages."""
        memory.add_message("user", "Message 1")
        memory.add_message("assistant", "Message 2")
        memory.add_message("user", "Message 3")

        messages = memory.get_messages()
        assert len(messages) == 3

        # Test with limit
        limited = memory.get_messages(limit=2)
        assert len(limited) == 2
        assert limited[0].content == "Message 2"

    def test_get_messages_for_anthropic(self, memory):
        """Test getting messages in Anthropic format."""
        memory.add_message("user", "Hello")
        memory.add_message("assistant", "Hi")

        messages = memory.get_messages_for_anthropic()
        assert len(messages) == 2
        assert messages[0]["role"] == "user"
        assert messages[0]["content"] == "Hello"

    def test_clear_memory(self, memory):
        """Test clearing memory."""
        memory.add_message("user", "Test")
        assert len(memory.messages) == 1

        memory.clear()
        assert len(memory.messages) == 0

    def test_trim_messages(self, memory):
        """Test automatic trimming when exceeding max messages."""
        # Add more messages than max_messages
        for i in range(15):
            memory.add_message("user", f"Message {i}")

        # Should be trimmed to max_messages
        assert len(memory.messages) == memory.max_messages

        # Should keep the most recent messages
        assert memory.messages[-1].content == "Message 14"

    def test_save_conversation(self, memory):
        """Test saving conversation to file."""
        memory.add_message("user", "Hello")
        memory.add_message("assistant", "Hi there")

        filepath = memory.save("test_conversation.json")
        assert filepath.exists()

        # Load and verify
        with open(filepath, 'r') as f:
            data = json.load(f)

        assert "messages" in data
        assert len(data["messages"]) == 2

    def test_save_conversation_auto_filename(self, memory):
        """Test saving with auto-generated filename."""
        memory.add_message("user", "Test")

        filepath = memory.save()
        assert filepath.exists()
        assert "conversation_" in filepath.name

    def test_load_conversation(self, memory, temp_dir):
        """Test loading conversation from file."""
        # Create a conversation file
        data = {
            "metadata": {
                "conversation_id": "test",
                "created_at": "2024-01-01T12:00:00",
                "updated_at": "2024-01-01T12:00:00",
                "message_count": 2,
                "title": None,
                "tags": []
            },
            "messages": [
                {
                    "role": "user",
                    "content": "Hello",
                    "timestamp": "2024-01-01T12:00:00",
                    "metadata": {}
                },
                {
                    "role": "assistant",
                    "content": "Hi",
                    "timestamp": "2024-01-01T12:01:00",
                    "metadata": {}
                }
            ]
        }

        filepath = temp_dir / "test.json"
        with open(filepath, 'w') as f:
            json.dump(data, f)

        # Load conversation
        memory.load("test.json")
        assert len(memory.messages) == 2
        assert memory.messages[0].content == "Hello"

    def test_load_nonexistent_file(self, memory):
        """Test loading nonexistent file raises error."""
        with pytest.raises(FileNotFoundError):
            memory.load("nonexistent.json")

    def test_load_invalid_json(self, memory, temp_dir):
        """Test loading invalid JSON raises error."""
        filepath = temp_dir / "invalid.json"
        with open(filepath, 'w') as f:
            f.write("not valid json{")

        with pytest.raises(ValueError, match="Invalid JSON"):
            memory.load("invalid.json")

    def test_list_saved_conversations(self, memory, temp_dir):
        """Test listing saved conversations."""
        # Save a few conversations
        memory.add_message("user", "Test 1")
        memory.save("conv1.json")

        memory.clear()
        memory.add_message("user", "Test 2")
        memory.save("conv2.json")

        # List conversations
        conversations = memory.list_saved_conversations()
        assert len(conversations) == 2
        assert all("filename" in conv for conv in conversations)

    def test_get_context_summary(self, memory):
        """Test getting conversation summary."""
        memory.add_message("user", "Hello")
        memory.add_message("assistant", "Hi")
        memory.add_message("user", "How are you?")

        summary = memory.get_context_summary()
        assert "Total messages: 3" in summary
        assert "User messages: 2" in summary
        assert "Assistant messages: 1" in summary

    def test_set_title(self, memory):
        """Test setting conversation title."""
        memory.set_title("My Conversation")

        assert memory.metadata is not None
        assert memory.metadata.title == "My Conversation"

    def test_metadata_updates_on_add_message(self, memory):
        """Test that metadata updates when messages are added."""
        memory.set_title("Test")
        initial_count = memory.metadata.message_count

        memory.add_message("user", "Hello")

        assert memory.metadata.message_count == initial_count + 1

    def test_save_and_load_preserves_metadata(self, memory):
        """Test that saving and loading preserves metadata."""
        memory.set_title("Important Conversation")
        memory.add_message("user", "Test")

        # Save
        filepath = memory.save("metadata_test.json")

        # Create new memory and load
        new_memory = ConversationMemory(storage_dir=memory.storage_dir)
        new_memory.load("metadata_test.json")

        assert new_memory.metadata.title == "Important Conversation"
        assert len(new_memory.messages) == 1


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
