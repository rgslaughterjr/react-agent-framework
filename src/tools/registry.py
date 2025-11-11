"""Tool registry system for managing agent tools."""

from typing import Callable, Dict, Any, Optional, Protocol
from dataclasses import dataclass
import inspect


class ToolFunction(Protocol):
    """Protocol for tool functions."""

    def __call__(self, *args: Any, **kwargs: Any) -> str:
        """Execute the tool and return a string result."""
        ...


@dataclass
class Tool:
    """Representation of a tool that the agent can use."""

    name: str
    description: str
    function: ToolFunction
    parameters: Dict[str, Any]

    def to_anthropic_format(self) -> Dict[str, Any]:
        """
        Convert tool to Anthropic API format.

        Returns:
            Dict containing tool specification for Anthropic API.
        """
        return {
            "name": self.name,
            "description": self.description,
            "input_schema": {
                "type": "object",
                "properties": self.parameters,
                "required": list(self.parameters.keys())
            }
        }

    def execute(self, **kwargs: Any) -> str:
        """
        Execute the tool with given arguments.

        Args:
            **kwargs: Tool-specific arguments.

        Returns:
            String result from tool execution.

        Raises:
            Exception: If tool execution fails.
        """
        try:
            result = self.function(**kwargs)
            return str(result)
        except Exception as e:
            raise Exception(f"Tool execution failed: {str(e)}") from e


class ToolRegistry:
    """Registry for managing available tools."""

    def __init__(self):
        """Initialize the tool registry."""
        self._tools: Dict[str, Tool] = {}

    def register(
        self,
        name: str,
        description: str,
        parameters: Dict[str, Any]
    ) -> Callable:
        """
        Decorator to register a tool function.

        Args:
            name: Unique name for the tool.
            description: Description of what the tool does.
            parameters: Dictionary describing the tool's parameters.

        Returns:
            Decorator function.

        Example:
            @tool_registry.register(
                name="calculator",
                description="Performs mathematical calculations",
                parameters={
                    "expression": {
                        "type": "string",
                        "description": "The mathematical expression to evaluate"
                    }
                }
            )
            def calculator(expression: str) -> str:
                return str(eval(expression))
        """
        def decorator(func: ToolFunction) -> ToolFunction:
            tool = Tool(
                name=name,
                description=description,
                function=func,
                parameters=parameters
            )
            self._tools[name] = tool
            return func
        return decorator

    def register_tool(self, tool: Tool) -> None:
        """
        Register a tool instance directly.

        Args:
            tool: Tool instance to register.
        """
        self._tools[tool.name] = tool

    def get_tool(self, name: str) -> Optional[Tool]:
        """
        Get a tool by name.

        Args:
            name: Name of the tool to retrieve.

        Returns:
            Tool instance or None if not found.
        """
        return self._tools.get(name)

    def get_all_tools(self) -> Dict[str, Tool]:
        """
        Get all registered tools.

        Returns:
            Dictionary mapping tool names to Tool instances.
        """
        return self._tools.copy()

    def get_tools_for_anthropic(self) -> list[Dict[str, Any]]:
        """
        Get all tools in Anthropic API format.

        Returns:
            List of tool specifications for Anthropic API.
        """
        return [tool.to_anthropic_format() for tool in self._tools.values()]

    def execute_tool(self, name: str, **kwargs: Any) -> str:
        """
        Execute a tool by name.

        Args:
            name: Name of the tool to execute.
            **kwargs: Arguments to pass to the tool.

        Returns:
            String result from tool execution.

        Raises:
            ValueError: If tool is not found.
            Exception: If tool execution fails.
        """
        tool = self.get_tool(name)
        if not tool:
            raise ValueError(f"Tool '{name}' not found in registry")
        return tool.execute(**kwargs)

    def list_tools(self) -> str:
        """
        Get a formatted list of available tools.

        Returns:
            String containing formatted list of tools and their descriptions.
        """
        if not self._tools:
            return "No tools registered."

        lines = ["Available Tools:", "=" * 50]
        for name, tool in self._tools.items():
            lines.append(f"\n{name}:")
            lines.append(f"  {tool.description}")
            if tool.parameters:
                lines.append("  Parameters:")
                for param_name, param_info in tool.parameters.items():
                    param_desc = param_info.get("description", "No description")
                    lines.append(f"    - {param_name}: {param_desc}")

        return "\n".join(lines)

    def clear(self) -> None:
        """Clear all registered tools."""
        self._tools.clear()


# Global registry instance
_global_registry = ToolRegistry()


def get_registry() -> ToolRegistry:
    """
    Get the global tool registry instance.

    Returns:
        Global ToolRegistry instance.
    """
    return _global_registry


def register_tool(
    name: str,
    description: str,
    parameters: Dict[str, Any]
) -> Callable:
    """
    Convenience decorator to register a tool with the global registry.

    Args:
        name: Unique name for the tool.
        description: Description of what the tool does.
        parameters: Dictionary describing the tool's parameters.

    Returns:
        Decorator function.
    """
    return _global_registry.register(name, description, parameters)
