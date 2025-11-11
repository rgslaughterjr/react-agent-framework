"""Interactive CLI for the ReAct agent framework."""

import sys
import logging
from pathlib import Path
from typing import Optional

from .agent.react_agent import ReActAgent
from .tools.registry import get_registry
from .tools import calculator, wikipedia, web_search
from .config.settings import load_config, AgentConfig


# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)

logger = logging.getLogger(__name__)


class AgentCLI:
    """Interactive command-line interface for the agent."""

    def __init__(self, config: AgentConfig):
        """
        Initialize CLI.

        Args:
            config: Agent configuration.
        """
        self.config = config

        # Initialize tool registry
        self.tool_registry = get_registry()

        # Initialize web search with API key if available
        if config.serper_api_key:
            from .tools.web_search import initialize_web_search
            initialize_web_search(config.serper_api_key)

        # Initialize agent
        self.agent = ReActAgent(
            config=config,
            tool_registry=self.tool_registry
        )

        self.running = True
        self.verbose = config.verbose

    def print_banner(self) -> None:
        """Print welcome banner."""
        banner = """
╔═══════════════════════════════════════════════════════════╗
║            ReAct Agent Framework - CLI v1.0               ║
║                                                           ║
║  An intelligent agent with reasoning and tool use         ║
╚═══════════════════════════════════════════════════════════╝

Type /help for available commands, or just ask a question!
        """
        print(banner)

    def print_help(self) -> None:
        """Print help information."""
        help_text = """
Available Commands:
  /help       - Show this help message
  /tools      - List available tools
  /history    - Show conversation summary
  /clear      - Clear conversation history
  /save       - Save current conversation
  /load       - Load a previous conversation
  /list       - List saved conversations
  /verbose    - Toggle verbose mode (show thinking process)
  /exit       - Exit the application

You can also just type your question directly!

Examples:
  What is the capital of France?
  Calculate 15 * 23 + 47
  Search for latest Python news
        """
        print(help_text)

    def handle_command(self, command: str) -> bool:
        """
        Handle a CLI command.

        Args:
            command: Command string (starting with /).

        Returns:
            True if should continue, False if should exit.
        """
        command = command.lower().strip()

        if command == "/help":
            self.print_help()

        elif command == "/tools":
            print("\n" + self.agent.list_tools())

        elif command == "/history":
            print("\n" + self.agent.get_conversation_summary())

        elif command == "/clear":
            self.agent.clear_memory()
            print("\n✓ Conversation history cleared.")

        elif command == "/save":
            try:
                filename = input("Enter filename (or press Enter for auto-generated): ").strip()
                filename = filename if filename else None
                path = self.agent.save_conversation(filename)
                print(f"\n✓ Conversation saved to: {path}")
            except Exception as e:
                print(f"\n✗ Error saving conversation: {e}")

        elif command == "/load":
            try:
                # List available conversations
                conversations = self.agent.memory.list_saved_conversations()

                if not conversations:
                    print("\nNo saved conversations found.")
                    return True

                print("\nSaved Conversations:")
                for i, conv in enumerate(conversations, 1):
                    title = conv.get("title", "Untitled")
                    filename = conv.get("filename", "")
                    message_count = conv.get("message_count", 0)
                    updated = conv.get("updated_at", "")[:19].replace("T", " ")

                    print(f"  {i}. {filename}")
                    print(f"     Title: {title} | Messages: {message_count} | Updated: {updated}")

                # Get user selection
                selection = input("\nEnter number to load (or press Enter to cancel): ").strip()

                if selection.isdigit():
                    idx = int(selection) - 1
                    if 0 <= idx < len(conversations):
                        filename = conversations[idx]["filename"]
                        self.agent.load_conversation(filename)
                        print(f"\n✓ Loaded conversation: {filename}")
                    else:
                        print("\n✗ Invalid selection.")
                else:
                    print("\nCancelled.")

            except Exception as e:
                print(f"\n✗ Error loading conversation: {e}")

        elif command == "/list":
            try:
                conversations = self.agent.memory.list_saved_conversations()

                if not conversations:
                    print("\nNo saved conversations found.")
                    return True

                print("\nSaved Conversations:")
                print("=" * 70)

                for i, conv in enumerate(conversations, 1):
                    title = conv.get("title", "Untitled")
                    filename = conv.get("filename", "")
                    message_count = conv.get("message_count", 0)
                    updated = conv.get("updated_at", "")[:19].replace("T", " ")

                    print(f"\n{i}. {filename}")
                    print(f"   Title: {title}")
                    print(f"   Messages: {message_count}")
                    print(f"   Last updated: {updated}")

                print("\n" + "=" * 70)

            except Exception as e:
                print(f"\n✗ Error listing conversations: {e}")

        elif command == "/verbose":
            self.verbose = not self.verbose
            status = "ON" if self.verbose else "OFF"
            print(f"\n✓ Verbose mode: {status}")

        elif command == "/exit":
            print("\nGoodbye!")
            return False

        else:
            print(f"\n✗ Unknown command: {command}")
            print("Type /help for available commands.")

        return True

    def run(self) -> None:
        """Run the interactive CLI."""
        self.print_banner()

        while self.running:
            try:
                # Get user input
                user_input = input("\n> ").strip()

                if not user_input:
                    continue

                # Handle commands
                if user_input.startswith("/"):
                    self.running = self.handle_command(user_input)
                    continue

                # Process with agent
                print("\nThinking...\n")

                try:
                    response = self.agent.run(user_input, verbose=self.verbose)
                    print(f"Assistant: {response}")

                except KeyboardInterrupt:
                    print("\n\n✗ Interrupted by user.")
                    continue

                except Exception as e:
                    logger.error(f"Error processing request: {e}", exc_info=True)
                    print(f"\n✗ Error: {str(e)}")
                    print("Please try again or rephrase your question.")

            except KeyboardInterrupt:
                print("\n\nUse /exit to quit.")
                continue

            except EOFError:
                print("\n\nGoodbye!")
                break


def main():
    """Main entry point for the CLI."""
    try:
        # Load configuration
        try:
            config = load_config()
        except ValueError as e:
            print(f"Configuration Error: {e}")
            print("\nPlease ensure:")
            print("1. You have a .env file with required API keys")
            print("2. Copy .env.example to .env and fill in your keys")
            sys.exit(1)

        # Create and run CLI
        cli = AgentCLI(config)
        cli.run()

    except KeyboardInterrupt:
        print("\n\nGoodbye!")
        sys.exit(0)

    except Exception as e:
        logger.error(f"Fatal error: {e}", exc_info=True)
        print(f"\nFatal Error: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()
