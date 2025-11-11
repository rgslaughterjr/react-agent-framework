"""Basic usage example for the ReAct agent framework."""

import sys
from pathlib import Path

# Add src to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from src.agent.react_agent import ReActAgent
from src.tools.registry import get_registry
from src.tools import calculator, wikipedia, web_search
from src.config.settings import load_config


def main():
    """Run a basic example of the agent."""
    print("=" * 60)
    print("ReAct Agent Framework - Basic Usage Example")
    print("=" * 60)

    # Load configuration
    try:
        config = load_config()
    except ValueError as e:
        print(f"\nError: {e}")
        print("Please create a .env file with your API keys.")
        print("See .env.example for the required format.")
        return

    # Get tool registry (tools are auto-registered on import)
    tool_registry = get_registry()

    # Initialize web search if API key is available
    if config.serper_api_key:
        from src.tools.web_search import initialize_web_search
        initialize_web_search(config.serper_api_key)

    # Create agent
    agent = ReActAgent(
        config=config,
        tool_registry=tool_registry
    )

    # Example questions
    questions = [
        "What is 25 * 37?",
        "Who invented Python programming language?",
        "What is the square root of 144?",
    ]

    for i, question in enumerate(questions, 1):
        print(f"\n{'=' * 60}")
        print(f"Question {i}: {question}")
        print(f"{'=' * 60}\n")

        try:
            response = agent.run(question, verbose=True)
            print(f"\nAnswer: {response}\n")

        except Exception as e:
            print(f"\nError: {e}\n")

    # Show conversation summary
    print(f"\n{'=' * 60}")
    print("Conversation Summary")
    print(f"{'=' * 60}")
    print(agent.get_conversation_summary())

    # Save conversation
    filepath = agent.save_conversation()
    print(f"\nConversation saved to: {filepath}")


if __name__ == "__main__":
    main()
