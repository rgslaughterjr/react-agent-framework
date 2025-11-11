"""Example demonstrating multi-turn conversation with memory."""

import sys
from pathlib import Path

# Add src to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from src.agent.react_agent import ReActAgent
from src.tools.registry import get_registry
from src.tools import calculator, wikipedia, web_search
from src.config.settings import load_config


def main():
    """Run a multi-turn conversation example."""
    print("=" * 60)
    print("ReAct Agent Framework - Conversation Demo")
    print("=" * 60)

    # Load configuration
    try:
        config = load_config()
    except ValueError as e:
        print(f"\nError: {e}")
        print("Please create a .env file with your API keys.")
        return

    # Get tool registry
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

    # Set conversation title
    agent.memory.set_title("Multi-turn Conversation Demo")

    print("\nThis demo shows how the agent maintains context across multiple turns.")
    print("The agent will remember previous questions and answers.\n")

    # Conversation turns demonstrating memory
    conversation = [
        "Who created the Python programming language?",
        "When was it created?",  # Refers to Python from previous question
        "Can you calculate how many years ago that was from 2024?",  # Refers to the date
        "What is that number multiplied by 2?",  # Refers to the calculation result
    ]

    for i, user_input in enumerate(conversation, 1):
        print(f"\n{'=' * 60}")
        print(f"Turn {i}")
        print(f"{'=' * 60}")
        print(f"User: {user_input}\n")

        try:
            response = agent.run(user_input, verbose=False)
            print(f"Assistant: {response}\n")

        except Exception as e:
            print(f"Error: {e}\n")

    # Show conversation summary
    print(f"\n{'=' * 60}")
    print("Conversation Summary")
    print(f"{'=' * 60}")
    print(agent.get_conversation_summary())

    # Show memory contents
    print(f"\n{'=' * 60}")
    print("Conversation History")
    print(f"{'=' * 60}")

    messages = agent.memory.get_messages()
    for i, msg in enumerate(messages, 1):
        print(f"\n{i}. [{msg.role.upper()}] {msg.content[:100]}...")

    # Save conversation
    filepath = agent.save_conversation("conversation_demo.json")
    print(f"\n{'=' * 60}")
    print(f"Conversation saved to: {filepath}")
    print(f"{'=' * 60}")

    # Demonstrate loading
    print("\n" + "=" * 60)
    print("Demonstrating conversation loading...")
    print("=" * 60)

    # Create a new agent and load the conversation
    new_agent = ReActAgent(
        config=config,
        tool_registry=tool_registry
    )

    new_agent.load_conversation("conversation_demo.json")
    print(f"\nLoaded conversation with {len(new_agent.memory.messages)} messages")

    # Continue the conversation
    print("\nContinuing the loaded conversation...")
    continuation = "Can you summarize what we've discussed so far?"

    print(f"\nUser: {continuation}\n")
    response = new_agent.run(continuation, verbose=False)
    print(f"Assistant: {response}\n")

    print("=" * 60)
    print("Conversation Demo Complete!")
    print("=" * 60)


if __name__ == "__main__":
    main()
