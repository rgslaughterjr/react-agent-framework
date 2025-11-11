"""Conversation memory management with persistence."""

import json
import logging
from pathlib import Path
from typing import List, Dict, Any, Optional
from dataclasses import dataclass, field, asdict
from datetime import datetime

logger = logging.getLogger(__name__)


@dataclass
class Message:
    """Represents a single message in the conversation."""

    role: str  # "user" or "assistant"
    content: str
    timestamp: str = field(default_factory=lambda: datetime.now().isoformat())
    metadata: Dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> Dict[str, Any]:
        """Convert message to dictionary."""
        return asdict(self)

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "Message":
        """Create message from dictionary."""
        return cls(**data)

    def to_anthropic_format(self) -> Dict[str, str]:
        """
        Convert to Anthropic API format.

        Returns:
            Dictionary with role and content.
        """
        return {
            "role": self.role,
            "content": self.content
        }


@dataclass
class ConversationMetadata:
    """Metadata about a conversation."""

    conversation_id: str
    created_at: str
    updated_at: str
    message_count: int
    title: Optional[str] = None
    tags: List[str] = field(default_factory=list)

    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary."""
        return asdict(self)

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "ConversationMetadata":
        """Create from dictionary."""
        return cls(**data)


class ConversationMemory:
    """Manages conversation history with persistence."""

    def __init__(
        self,
        max_messages: int = 50,
        storage_dir: Optional[Path] = None
    ):
        """
        Initialize conversation memory.

        Args:
            max_messages: Maximum number of messages to keep in memory.
            storage_dir: Directory for storing conversations. If None, uses ./conversations
        """
        self.max_messages = max_messages
        self.storage_dir = storage_dir or Path("./conversations")
        self.storage_dir.mkdir(parents=True, exist_ok=True)

        self.messages: List[Message] = []
        self.metadata: Optional[ConversationMetadata] = None

    def add_message(self, role: str, content: str, metadata: Optional[Dict[str, Any]] = None) -> None:
        """
        Add a message to the conversation.

        Args:
            role: Message role ("user" or "assistant").
            content: Message content.
            metadata: Optional metadata for the message.
        """
        if role not in ["user", "assistant"]:
            raise ValueError(f"Invalid role: {role}. Must be 'user' or 'assistant'")

        message = Message(
            role=role,
            content=content,
            metadata=metadata or {}
        )

        self.messages.append(message)

        # Trim if exceeds max messages
        if len(self.messages) > self.max_messages:
            self._trim_messages()

        # Update metadata
        if self.metadata:
            self.metadata.updated_at = datetime.now().isoformat()
            self.metadata.message_count = len(self.messages)

    def _trim_messages(self) -> None:
        """Trim messages to stay within max limit."""
        if len(self.messages) <= self.max_messages:
            return

        # Keep the most recent messages
        removed_count = len(self.messages) - self.max_messages
        self.messages = self.messages[removed_count:]

        logger.info(f"Trimmed {removed_count} old messages from memory")

    def get_messages(self, limit: Optional[int] = None) -> List[Message]:
        """
        Get conversation messages.

        Args:
            limit: Optional limit on number of messages to return.

        Returns:
            List of messages.
        """
        if limit:
            return self.messages[-limit:]
        return self.messages.copy()

    def get_messages_for_anthropic(self, limit: Optional[int] = None) -> List[Dict[str, str]]:
        """
        Get messages in Anthropic API format.

        Args:
            limit: Optional limit on number of messages to return.

        Returns:
            List of messages in Anthropic format.
        """
        messages = self.get_messages(limit)
        return [msg.to_anthropic_format() for msg in messages]

    def clear(self) -> None:
        """Clear all messages from memory."""
        self.messages.clear()
        logger.info("Conversation memory cleared")

    def save(self, filename: Optional[str] = None) -> Path:
        """
        Save conversation to file.

        Args:
            filename: Optional filename. If None, generates one from timestamp.

        Returns:
            Path to saved file.
        """
        if not filename:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            filename = f"conversation_{timestamp}.json"

        filepath = self.storage_dir / filename

        # Create or update metadata
        if not self.metadata:
            self.metadata = ConversationMetadata(
                conversation_id=filepath.stem,
                created_at=datetime.now().isoformat(),
                updated_at=datetime.now().isoformat(),
                message_count=len(self.messages)
            )
        else:
            self.metadata.updated_at = datetime.now().isoformat()
            self.metadata.message_count = len(self.messages)

        # Prepare data
        data = {
            "metadata": self.metadata.to_dict(),
            "messages": [msg.to_dict() for msg in self.messages]
        }

        # Save to file
        with open(filepath, 'w', encoding='utf-8') as f:
            json.dump(data, f, indent=2, ensure_ascii=False)

        logger.info(f"Conversation saved to {filepath}")
        return filepath

    def load(self, filename: str) -> None:
        """
        Load conversation from file.

        Args:
            filename: Filename to load from.

        Raises:
            FileNotFoundError: If file doesn't exist.
            ValueError: If file format is invalid.
        """
        filepath = self.storage_dir / filename

        if not filepath.exists():
            raise FileNotFoundError(f"Conversation file not found: {filepath}")

        try:
            with open(filepath, 'r', encoding='utf-8') as f:
                data = json.load(f)

            # Load metadata
            if "metadata" in data:
                self.metadata = ConversationMetadata.from_dict(data["metadata"])

            # Load messages
            self.messages = [
                Message.from_dict(msg_data)
                for msg_data in data.get("messages", [])
            ]

            logger.info(f"Loaded conversation from {filepath} ({len(self.messages)} messages)")

        except json.JSONDecodeError as e:
            raise ValueError(f"Invalid JSON in conversation file: {e}") from e
        except Exception as e:
            raise ValueError(f"Error loading conversation: {e}") from e

    def list_saved_conversations(self) -> List[Dict[str, Any]]:
        """
        List all saved conversations.

        Returns:
            List of conversation metadata dictionaries.
        """
        conversations = []

        for filepath in self.storage_dir.glob("*.json"):
            try:
                with open(filepath, 'r', encoding='utf-8') as f:
                    data = json.load(f)

                metadata = data.get("metadata", {})
                metadata["filename"] = filepath.name

                conversations.append(metadata)

            except Exception as e:
                logger.warning(f"Error reading {filepath}: {e}")
                continue

        # Sort by updated_at (most recent first)
        conversations.sort(
            key=lambda x: x.get("updated_at", ""),
            reverse=True
        )

        return conversations

    def get_context_summary(self) -> str:
        """
        Get a summary of the current conversation context.

        Returns:
            String summary of the conversation.
        """
        if not self.messages:
            return "No conversation history."

        user_messages = sum(1 for msg in self.messages if msg.role == "user")
        assistant_messages = sum(1 for msg in self.messages if msg.role == "assistant")

        summary = [
            f"Conversation Summary:",
            f"  Total messages: {len(self.messages)}",
            f"  User messages: {user_messages}",
            f"  Assistant messages: {assistant_messages}",
        ]

        if self.metadata:
            summary.append(f"  Created: {self.metadata.created_at}")
            if self.metadata.title:
                summary.append(f"  Title: {self.metadata.title}")

        return "\n".join(summary)

    def set_title(self, title: str) -> None:
        """
        Set a title for the conversation.

        Args:
            title: Conversation title.
        """
        if not self.metadata:
            self.metadata = ConversationMetadata(
                conversation_id=f"conversation_{datetime.now().strftime('%Y%m%d_%H%M%S')}",
                created_at=datetime.now().isoformat(),
                updated_at=datetime.now().isoformat(),
                message_count=len(self.messages)
            )

        self.metadata.title = title
        logger.info(f"Conversation title set to: {title}")
