"""Example of creating and using a custom tool."""

import sys
from pathlib import Path
from datetime import datetime

# Add src to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from src.agent.react_agent import ReActAgent
from src.tools.registry import get_registry, register_tool
from src.tools import calculator, wikipedia, web_search
from src.config.settings import load_config


# Define custom tools using the decorator

@register_tool(
    name="get_current_time",
    description="Get the current date and time in a human-readable format.",
    parameters={}
)
def get_current_time() -> str:
    """Get current time."""
    now = datetime.now()
    return now.strftime("%Y-%m-%d %H:%M:%S %Z")


@register_tool(
    name="reverse_string",
    description="Reverse a string. Useful for testing or creating palindromes.",
    parameters={
        "text": {
            "type": "string",
            "description": "The text to reverse"
        }
    }
)
def reverse_string(text: str) -> str:
    """Reverse a string."""
    return text[::-1]


@register_tool(
    name="count_words",
    description="Count the number of words in a text string.",
    parameters={
        "text": {
            "type": "string",
            "description": "The text to count words in"
        }
    }
)
def count_words(text: str) -> str:
    """Count words in text."""
    words = text.split()
    return f"Word count: {len(words)}"


def main():
    """Run example with custom tools."""
    print("=" * 60)
    print("ReAct Agent Framework - Custom Tool Example")
    print("=" * 60)

    # Load configuration
    try:
        config = load_config()
    except ValueError as e:
        print(f"\nError: {e}")
        print("Please create a .env file with your API keys.")
        return

    # Get tool registry (all tools including custom ones are registered)
    tool_registry = get_registry()

    # Initialize web search if available
    if config.serper_api_key:
        from src.tools.web_search import initialize_web_search
        initialize_web_search(config.serper_api_key)

    # Create agent
    agent = ReActAgent(
        config=config,
        tool_registry=tool_registry
    )

    # Show available tools
    print("\nAvailable Tools:")
    print(agent.list_tools())

    # Example questions using custom tools
    questions = [
        "What is the current date and time?",
        "Reverse the string 'Hello World'",
        "How many words are in the sentence 'The quick brown fox jumps over the lazy dog'?",
        "What is 15 * 23 and then reverse that number?",
    ]

    for i, question in enumerate(questions, 1):
        print(f"\n{'=' * 60}")
        print(f"Question {i}: {question}")
        print(f"{'=' * 60}\n")

        try:
            response = agent.run(question, verbose=False)
            print(f"Answer: {response}\n")

        except Exception as e:
            print(f"Error: {e}\n")

    print(f"\n{'=' * 60}")
    print("Custom Tool Example Complete!")
    print(f"{'=' * 60}")


if __name__ == "__main__":
    main()
