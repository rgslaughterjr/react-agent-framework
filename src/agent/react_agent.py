"""ReAct agent implementation with tool integration."""

import json
import logging
from typing import Optional, Dict, Any, List
from anthropic import Anthropic

from .memory import ConversationMemory
from .error_handler import RetryHandler, CircuitBreaker
from ..tools.registry import ToolRegistry
from ..config.settings import AgentConfig

logger = logging.getLogger(__name__)


class ReActAgent:
    """
    ReAct (Reasoning and Acting) agent implementation.

    Uses chain-of-thought reasoning with tool execution capabilities.
    """

    def __init__(
        self,
        config: AgentConfig,
        tool_registry: ToolRegistry,
        memory: Optional[ConversationMemory] = None
    ):
        """
        Initialize ReAct agent.

        Args:
            config: Agent configuration.
            tool_registry: Registry of available tools.
            memory: Optional conversation memory. If None, creates new memory.
        """
        self.config = config
        self.tool_registry = tool_registry
        self.memory = memory or ConversationMemory(
            max_messages=config.max_memory_messages,
            storage_dir=config.memory_dir
        )

        # Initialize Anthropic client
        self.client = Anthropic(api_key=config.anthropic_api_key)

        # Initialize error handling
        self.retry_handler = RetryHandler(
            max_retries=config.max_retries,
            base_delay=config.retry_base_delay,
            max_delay=config.retry_max_delay
        )

        self.circuit_breaker = CircuitBreaker(
            threshold=config.circuit_breaker_threshold,
            timeout=config.circuit_breaker_timeout
        )

        # System prompt for ReAct behavior
        self.system_prompt = """You are a helpful AI assistant with access to tools.

When responding to questions:
1. Think step-by-step about what information you need
2. Use tools when you need external information or capabilities
3. Reason about the results you get from tools
4. Provide clear, concise answers to the user

Available tools will be provided in each request. Use them wisely and only when necessary."""

    def run(self, user_input: str, verbose: bool = False) -> str:
        """
        Process user input and generate response.

        Args:
            user_input: User's question or request.
            verbose: Whether to show detailed thinking process.

        Returns:
            Agent's response.

        Raises:
            Exception: If agent execution fails after retries.
        """
        if verbose or self.config.verbose:
            logger.info(f"User: {user_input}")

        # Add user message to memory
        self.memory.add_message("user", user_input)

        # Get conversation history
        messages = self.memory.get_messages_for_anthropic()

        # Run agent loop
        response = self._execute_agent_loop(messages, verbose)

        # Add assistant response to memory
        self.memory.add_message("assistant", response)

        return response

    def _execute_agent_loop(self, messages: List[Dict[str, str]], verbose: bool) -> str:
        """
        Execute the main agent reasoning loop.

        Args:
            messages: Conversation history in Anthropic format.
            verbose: Whether to show detailed process.

        Returns:
            Final response text.
        """
        iteration = 0
        final_response = ""

        while iteration < self.config.max_iterations:
            iteration += 1

            if verbose:
                logger.info(f"\n--- Iteration {iteration} ---")

            try:
                # Make API call with retry logic
                response = self.retry_handler.execute(
                    self._make_api_call,
                    messages
                )

                # Check stop reason
                if response.stop_reason == "end_turn":
                    # Extract final text response
                    for block in response.content:
                        if block.type == "text":
                            final_response = block.text
                            break
                    break

                elif response.stop_reason == "tool_use":
                    # Process tool calls
                    tool_results = []
                    response_text = ""

                    for block in response.content:
                        if block.type == "text":
                            response_text = block.text
                            if verbose:
                                logger.info(f"Thinking: {response_text}")

                        elif block.type == "tool_use":
                            if verbose:
                                logger.info(f"Using tool: {block.name}")
                                logger.info(f"Tool input: {json.dumps(block.input, indent=2)}")

                            # Execute tool
                            try:
                                result = self.circuit_breaker.call(
                                    self.tool_registry.execute_tool,
                                    block.name,
                                    **block.input
                                )

                                if verbose:
                                    logger.info(f"Tool result: {result[:200]}...")

                                tool_results.append({
                                    "type": "tool_result",
                                    "tool_use_id": block.id,
                                    "content": result
                                })

                            except Exception as e:
                                error_msg = f"Error executing tool {block.name}: {str(e)}"
                                logger.error(error_msg)

                                tool_results.append({
                                    "type": "tool_result",
                                    "tool_use_id": block.id,
                                    "content": error_msg,
                                    "is_error": True
                                })

                    # Add assistant message with tool use
                    messages.append({
                        "role": "assistant",
                        "content": response.content
                    })

                    # Add tool results
                    messages.append({
                        "role": "user",
                        "content": tool_results
                    })

                    # Continue loop to get final response
                    continue

                else:
                    # Unexpected stop reason
                    logger.warning(f"Unexpected stop reason: {response.stop_reason}")
                    final_response = "I encountered an unexpected situation. Please try again."
                    break

            except Exception as e:
                logger.error(f"Error in agent loop: {str(e)}")
                final_response = f"I encountered an error: {str(e)}. Please try again."
                break

        if iteration >= self.config.max_iterations:
            logger.warning(f"Reached max iterations ({self.config.max_iterations})")
            if not final_response:
                final_response = "I've reached my thinking limit. Let me summarize what I found so far."

        return final_response

    def _make_api_call(self, messages: List[Dict[str, Any]]) -> Any:
        """
        Make API call to Anthropic.

        Args:
            messages: List of messages in Anthropic format.

        Returns:
            API response.
        """
        # Get tools in Anthropic format
        tools = self.tool_registry.get_tools_for_anthropic()

        # Make API call
        response = self.client.messages.create(
            model=self.config.model,
            max_tokens=self.config.max_tokens,
            temperature=self.config.temperature,
            system=self.system_prompt,
            messages=messages,
            tools=tools if tools else None
        )

        return response

    def clear_memory(self) -> None:
        """Clear conversation memory."""
        self.memory.clear()
        logger.info("Agent memory cleared")

    def save_conversation(self, filename: Optional[str] = None) -> str:
        """
        Save conversation to file.

        Args:
            filename: Optional filename for saved conversation.

        Returns:
            Path to saved file.
        """
        path = self.memory.save(filename)
        return str(path)

    def load_conversation(self, filename: str) -> None:
        """
        Load conversation from file.

        Args:
            filename: Filename to load.
        """
        self.memory.load(filename)
        logger.info("Conversation loaded")

    def get_conversation_summary(self) -> str:
        """
        Get summary of current conversation.

        Returns:
            Summary text.
        """
        return self.memory.get_context_summary()

    def list_tools(self) -> str:
        """
        Get list of available tools.

        Returns:
            Formatted string of available tools.
        """
        return self.tool_registry.list_tools()
