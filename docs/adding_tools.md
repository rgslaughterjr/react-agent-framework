# Adding Custom Tools

This guide explains how to create and register custom tools for the ReAct Agent Framework.

## Table of Contents

- [Overview](#overview)
- [Quick Start](#quick-start)
- [Tool Anatomy](#tool-anatomy)
- [Registration Methods](#registration-methods)
- [Best Practices](#best-practices)
- [Examples](#examples)
- [Testing Your Tools](#testing-your-tools)
- [Common Patterns](#common-patterns)

## Overview

Tools extend the agent's capabilities by providing access to external services, computations, or data sources. The framework uses a decorator-based registration system that makes adding tools simple and intuitive.

### What Makes a Good Tool?

A good tool should:
- **Do one thing well**: Single responsibility
- **Be reliable**: Handle errors gracefully
- **Be fast**: Complete within reasonable time
- **Be documented**: Clear description and parameters
- **Return strings**: All results as formatted strings

## Quick Start

Here's the simplest example of a custom tool:

```python
from src.tools.registry import register_tool

@register_tool(
    name="hello_world",
    description="Returns a hello world message",
    parameters={}
)
def hello_world() -> str:
    """Return a greeting."""
    return "Hello, World!"
```

That's it! Your tool is now available to the agent.

## Tool Anatomy

Every tool consists of three parts:

### 1. Decorator with Metadata

```python
@register_tool(
    name="tool_name",           # Unique identifier
    description="What it does", # Shown to the model
    parameters={                # Input specification
        "param_name": {
            "type": "string",
            "description": "What this parameter is for"
        }
    }
)
```

### 2. Function Implementation

```python
def tool_function(param_name: str) -> str:
    """
    Function that implements the tool.

    Args:
        param_name: Description of parameter

    Returns:
        String result
    """
    # Your implementation here
    result = do_something(param_name)
    return str(result)
```

### 3. Return Value

Tools must return strings. Convert your results appropriately:

```python
# Good
return "The answer is 42"
return json.dumps({"result": data})
return f"Found {count} results"

# Bad
return 42              # Not a string
return {"data": x}     # Not a string
return None            # Not a string
```

## Registration Methods

### Method 1: Decorator (Recommended)

Use the `@register_tool` decorator:

```python
from src.tools.registry import register_tool

@register_tool(
    name="my_tool",
    description="Does something useful",
    parameters={
        "input": {
            "type": "string",
            "description": "The input to process"
        }
    }
)
def my_tool(input: str) -> str:
    return f"Processed: {input}"
```

### Method 2: Direct Registration

Register a tool directly with the registry:

```python
from src.tools.registry import Tool, get_registry

def my_function(x: str) -> str:
    return x.upper()

tool = Tool(
    name="uppercase",
    description="Converts text to uppercase",
    function=my_function,
    parameters={
        "x": {"type": "string", "description": "Text to convert"}
    }
)

registry = get_registry()
registry.register_tool(tool)
```

## Best Practices

### 1. Clear Descriptions

The model uses descriptions to decide when to use your tool. Be specific:

```python
# Bad
description="Does math"

# Good
description="Evaluates mathematical expressions including basic arithmetic, "
            "trigonometry, and logarithms. Example: 'sqrt(16) + log(100, 10)'"
```

### 2. Parameter Specifications

Provide detailed parameter descriptions:

```python
parameters={
    "query": {
        "type": "string",
        "description": "The search query. Can be a question or keywords. "
                      "Example: 'capital of France' or 'What is Python?'"
    },
    "limit": {
        "type": "integer",
        "description": "Maximum number of results to return. "
                      "Must be between 1 and 10. Default: 5"
    }
}
```

### 3. Error Handling

Always handle errors gracefully:

```python
@register_tool(
    name="divide",
    description="Divides two numbers",
    parameters={
        "a": {"type": "number", "description": "Dividend"},
        "b": {"type": "number", "description": "Divisor"}
    }
)
def divide(a: float, b: float) -> str:
    try:
        if b == 0:
            return "Error: Cannot divide by zero"
        result = a / b
        return str(result)
    except Exception as e:
        return f"Error: {str(e)}"
```

### 4. Input Validation

Validate inputs before processing:

```python
@register_tool(
    name="repeat",
    description="Repeats text N times",
    parameters={
        "text": {"type": "string", "description": "Text to repeat"},
        "count": {"type": "integer", "description": "How many times"}
    }
)
def repeat(text: str, count: int) -> str:
    # Validate
    if not text:
        return "Error: Text cannot be empty"
    if count < 1 or count > 100:
        return "Error: Count must be between 1 and 100"

    # Process
    return text * count
```

### 5. Type Hints

Use type hints for better code quality:

```python
from typing import List, Dict, Any

@register_tool(...)
def my_tool(
    text: str,
    count: int,
    options: Dict[str, Any]
) -> str:
    ...
```

## Examples

### Example 1: Date/Time Tool

```python
from datetime import datetime
from src.tools.registry import register_tool

@register_tool(
    name="get_current_time",
    description="Get the current date and time in ISO format",
    parameters={}
)
def get_current_time() -> str:
    """Get current timestamp."""
    now = datetime.now()
    return now.strftime("%Y-%m-%d %H:%M:%S")
```

### Example 2: File Operations

```python
from pathlib import Path
from src.tools.registry import register_tool

@register_tool(
    name="read_file",
    description="Read contents of a text file",
    parameters={
        "filepath": {
            "type": "string",
            "description": "Path to the file to read"
        }
    }
)
def read_file(filepath: str) -> str:
    """Read a file safely."""
    try:
        path = Path(filepath)

        # Security check
        if not path.exists():
            return f"Error: File not found: {filepath}"

        if not path.is_file():
            return f"Error: Not a file: {filepath}"

        # Read with size limit
        if path.stat().st_size > 1_000_000:  # 1MB limit
            return "Error: File too large (max 1MB)"

        content = path.read_text()
        return content

    except PermissionError:
        return f"Error: Permission denied: {filepath}"
    except Exception as e:
        return f"Error reading file: {str(e)}"
```

### Example 3: API Integration

```python
import urllib.request
import json
from src.tools.registry import register_tool

@register_tool(
    name="get_weather",
    description="Get current weather for a city",
    parameters={
        "city": {
            "type": "string",
            "description": "City name (e.g., 'London', 'New York')"
        }
    }
)
def get_weather(city: str) -> str:
    """Fetch weather data (example - requires API key)."""
    try:
        # This is a example - you'd need a real API key
        api_key = "your_api_key"
        url = f"https://api.weather.com/v1/current?city={city}&key={api_key}"

        req = urllib.request.Request(url)
        with urllib.request.urlopen(req, timeout=10) as response:
            data = json.loads(response.read())

        temp = data.get("temperature")
        conditions = data.get("conditions")

        return f"Weather in {city}: {temp}°C, {conditions}"

    except Exception as e:
        return f"Error fetching weather: {str(e)}"
```

### Example 4: Data Processing

```python
import json
from typing import List
from src.tools.registry import register_tool

@register_tool(
    name="analyze_text",
    description="Analyze text and return statistics",
    parameters={
        "text": {
            "type": "string",
            "description": "The text to analyze"
        }
    }
)
def analyze_text(text: str) -> str:
    """Analyze text and return statistics."""
    if not text:
        return "Error: Text cannot be empty"

    # Calculate statistics
    words = text.split()
    sentences = text.count('.') + text.count('!') + text.count('?')
    chars = len(text)
    unique_words = len(set(word.lower() for word in words))

    # Format results
    stats = {
        "character_count": chars,
        "word_count": len(words),
        "sentence_count": sentences,
        "unique_words": unique_words,
        "avg_word_length": round(sum(len(w) for w in words) / len(words), 2) if words else 0
    }

    return json.dumps(stats, indent=2)
```

## Testing Your Tools

Always test your tools before deploying:

### Unit Tests

```python
import pytest
from src.tools.registry import ToolRegistry

def test_my_tool():
    """Test my_tool functionality."""
    registry = ToolRegistry()

    # Register your tool
    @registry.register(
        name="test_tool",
        description="Test",
        parameters={"x": {"type": "string"}}
    )
    def test_tool(x: str) -> str:
        return x.upper()

    # Test execution
    result = registry.execute_tool("test_tool", x="hello")
    assert result == "HELLO"

def test_my_tool_error_handling():
    """Test error handling."""
    # Test with invalid input
    result = my_tool("")
    assert "Error" in result
```

### Integration Tests

```python
def test_tool_with_agent():
    """Test tool works with agent."""
    from src.agent.react_agent import ReActAgent
    from src.tools.registry import get_registry
    from src.config.settings import AgentConfig

    # Setup
    config = AgentConfig(...)
    registry = get_registry()
    agent = ReActAgent(config, registry)

    # Test
    response = agent.run("Use my tool with input X")
    assert "expected output" in response.lower()
```

## Common Patterns

### Pattern 1: Caching Results

```python
from functools import lru_cache

@lru_cache(maxsize=100)
def _fetch_data(key: str) -> str:
    """Expensive operation with caching."""
    # Fetch data...
    return result

@register_tool(...)
def cached_tool(key: str) -> str:
    return _fetch_data(key)
```

### Pattern 2: Configurable Tools

```python
class WeatherTool:
    def __init__(self, api_key: str):
        self.api_key = api_key

    def get_weather(self, city: str) -> str:
        # Use self.api_key
        ...

# Initialize with config
api_key = os.getenv("WEATHER_API_KEY")
weather_tool = WeatherTool(api_key)

# Register bound method
@register_tool(...)
def get_weather(city: str) -> str:
    return weather_tool.get_weather(city)
```

### Pattern 3: Multi-Step Tools

```python
@register_tool(
    name="complex_task",
    description="Performs a multi-step process",
    parameters={"input": {"type": "string"}}
)
def complex_task(input: str) -> str:
    """Tool that does multiple steps."""
    try:
        # Step 1: Validate
        if not validate(input):
            return "Error: Invalid input"

        # Step 2: Process
        intermediate = process(input)

        # Step 3: Transform
        result = transform(intermediate)

        # Step 4: Format
        return format_result(result)

    except Exception as e:
        return f"Error in step X: {str(e)}"
```

### Pattern 4: Tool Composition

```python
# Individual tools
@register_tool(...)
def fetch_data(source: str) -> str:
    ...

@register_tool(...)
def process_data(data: str) -> str:
    ...

# Composite tool
@register_tool(
    name="fetch_and_process",
    description="Fetches and processes data in one step",
    parameters={"source": {"type": "string"}}
)
def fetch_and_process(source: str) -> str:
    """Composite tool using other tools."""
    # Fetch
    data = fetch_data(source)
    if "Error" in data:
        return data

    # Process
    result = process_data(data)
    return result
```

## Advanced Topics

### Async Tools (Future)

```python
# Future support for async tools
import asyncio

@register_tool(...)
async def async_tool(input: str) -> str:
    """Async tool for concurrent operations."""
    results = await asyncio.gather(
        fetch_from_api_1(input),
        fetch_from_api_2(input),
    )
    return combine(results)
```

### Streaming Tools (Future)

```python
# Future support for streaming results
@register_tool(...)
def streaming_tool(query: str) -> Iterator[str]:
    """Stream results as they arrive."""
    for chunk in fetch_stream(query):
        yield process(chunk)
```

## Troubleshooting

### Tool Not Being Called

1. Check description clarity
2. Verify parameter specifications
3. Test tool directly
4. Check for similar tools (model might prefer others)

### Tool Errors

1. Add more error handling
2. Validate inputs thoroughly
3. Return descriptive error messages
4. Log errors for debugging

### Performance Issues

1. Add timeouts
2. Implement caching
3. Optimize heavy computations
4. Consider async execution

## Summary

Creating tools is straightforward:

1. Write a function that returns a string
2. Add error handling
3. Decorate with `@register_tool`
4. Provide clear descriptions
5. Test thoroughly

For more examples, see the `examples/custom_tool.py` file or the built-in tools in `src/tools/`.
