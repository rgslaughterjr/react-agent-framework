# API Reference

Complete API reference for the ReAct Agent Framework.

## Core Modules

### `src.agent.react_agent`

#### `ReActAgent`

Main agent class implementing the ReAct pattern.

```python
class ReActAgent:
    def __init__(
        self,
        config: AgentConfig,
        tool_registry: ToolRegistry,
        memory: Optional[ConversationMemory] = None
    )
```

**Parameters:**
- `config`: Configuration object with API keys and settings
- `tool_registry`: Registry containing available tools
- `memory`: Optional conversation memory (creates new if None)

**Methods:**

##### `run(user_input: str, verbose: bool = False) -> str`

Process user input and generate response.

**Parameters:**
- `user_input`: User's question or request
- `verbose`: Whether to show detailed thinking process

**Returns:** Agent's response as string

**Raises:** `Exception` if agent execution fails after retries

##### `clear_memory() -> None`

Clear all conversation history from memory.

##### `save_conversation(filename: Optional[str] = None) -> str`

Save current conversation to file.

**Parameters:**
- `filename`: Optional filename (auto-generated if None)

**Returns:** Path to saved file

##### `load_conversation(filename: str) -> None`

Load a previous conversation from file.

**Parameters:**
- `filename`: Name of file to load

##### `get_conversation_summary() -> str`

Get summary of current conversation.

**Returns:** Formatted summary string

##### `list_tools() -> str`

Get formatted list of available tools.

**Returns:** String describing all registered tools

---

### `src.agent.memory`

#### `Message`

Represents a single conversation message.

```python
@dataclass
class Message:
    role: str  # "user" or "assistant"
    content: str
    timestamp: str
    metadata: Dict[str, Any]
```

**Methods:**

##### `to_dict() -> Dict[str, Any]`

Convert message to dictionary.

##### `from_dict(data: Dict[str, Any]) -> Message`

Create message from dictionary (class method).

##### `to_anthropic_format() -> Dict[str, str]`

Convert to Anthropic API format.

---

#### `ConversationMemory`

Manages conversation history with persistence.

```python
class ConversationMemory:
    def __init__(
        self,
        max_messages: int = 50,
        storage_dir: Optional[Path] = None
    )
```

**Parameters:**
- `max_messages`: Maximum messages to keep in memory
- `storage_dir`: Directory for storing conversations

**Methods:**

##### `add_message(role: str, content: str, metadata: Optional[Dict] = None) -> None`

Add a message to conversation.

**Parameters:**
- `role`: Either "user" or "assistant"
- `content`: Message content
- `metadata`: Optional metadata dictionary

**Raises:** `ValueError` if role is invalid

##### `get_messages(limit: Optional[int] = None) -> List[Message]`

Get conversation messages.

**Parameters:**
- `limit`: Optional limit on number of messages

**Returns:** List of Message objects

##### `get_messages_for_anthropic(limit: Optional[int] = None) -> List[Dict[str, str]]`

Get messages in Anthropic API format.

##### `clear() -> None`

Clear all messages from memory.

##### `save(filename: Optional[str] = None) -> Path`

Save conversation to JSON file.

**Returns:** Path to saved file

##### `load(filename: str) -> None`

Load conversation from JSON file.

**Raises:**
- `FileNotFoundError`: If file doesn't exist
- `ValueError`: If file format is invalid

##### `list_saved_conversations() -> List[Dict[str, Any]]`

List all saved conversations.

**Returns:** List of conversation metadata dictionaries

##### `get_context_summary() -> str`

Get summary of current conversation.

##### `set_title(title: str) -> None`

Set a title for the conversation.

---

### `src.agent.error_handler`

#### `ErrorClassifier`

Classifies errors for retry decisions.

**Methods:**

##### `classify(error: Exception) -> ErrorClassification`

Classify an exception (class method).

**Returns:** ErrorClassification object with retry decision

---

#### `RetryHandler`

Handles retry logic with exponential backoff.

```python
class RetryHandler:
    def __init__(
        self,
        max_retries: int = 3,
        base_delay: float = 1.0,
        max_delay: float = 60.0,
        exponential_base: float = 2.0
    )
```

**Methods:**

##### `execute(func: Callable, *args, **kwargs) -> Any`

Execute function with retry logic.

**Raises:** Exception if all retries exhausted

---

#### `CircuitBreaker`

Implements circuit breaker pattern.

```python
class CircuitBreaker:
    def __init__(
        self,
        threshold: int = 5,
        timeout: float = 60.0
    )
```

**Parameters:**
- `threshold`: Failures before opening circuit
- `timeout`: Seconds before attempting reset

**Methods:**

##### `call(func: Callable, *args, **kwargs) -> Any`

Call function with circuit breaker protection.

**Raises:** Exception if circuit is open or function fails

##### `reset() -> None`

Reset circuit breaker state.

---

#### `with_retry`

Decorator for adding retry logic.

```python
@with_retry(
    max_retries: int = 3,
    base_delay: float = 1.0,
    max_delay: float = 60.0
)
def my_function():
    ...
```

---

### `src.tools.registry`

#### `Tool`

Represents a tool with metadata.

```python
@dataclass
class Tool:
    name: str
    description: str
    function: Callable
    parameters: Dict[str, Any]
```

**Methods:**

##### `to_anthropic_format() -> Dict[str, Any]`

Convert to Anthropic API format.

##### `execute(**kwargs) -> str`

Execute the tool with given arguments.

---

#### `ToolRegistry`

Central registry for tools.

```python
class ToolRegistry:
    def __init__(self)
```

**Methods:**

##### `register(name: str, description: str, parameters: Dict) -> Callable`

Decorator to register a tool.

**Returns:** Decorator function

**Example:**
```python
@registry.register(
    name="my_tool",
    description="Does something",
    parameters={"x": {"type": "string"}}
)
def my_tool(x: str) -> str:
    return f"Result: {x}"
```

##### `register_tool(tool: Tool) -> None`

Register a tool instance directly.

##### `get_tool(name: str) -> Optional[Tool]`

Get a tool by name.

##### `get_all_tools() -> Dict[str, Tool]`

Get all registered tools.

##### `get_tools_for_anthropic() -> List[Dict[str, Any]]`

Get all tools in Anthropic API format.

##### `execute_tool(name: str, **kwargs) -> str`

Execute a tool by name.

**Raises:**
- `ValueError`: If tool not found
- `Exception`: If tool execution fails

##### `list_tools() -> str`

Get formatted list of tools.

##### `clear() -> None`

Clear all registered tools.

---

#### `get_registry()`

Get the global tool registry instance.

**Returns:** Global ToolRegistry

---

#### `register_tool`

Convenience decorator for global registry.

```python
@register_tool(
    name="tool_name",
    description="What it does",
    parameters={...}
)
def my_function(...) -> str:
    ...
```

---

### `src.config.settings`

#### `AgentConfig`

Configuration dataclass.

```python
@dataclass
class AgentConfig:
    # API Configuration
    anthropic_api_key: str
    serper_api_key: str

    # Model Configuration
    model: str
    max_tokens: int
    temperature: float

    # Agent Configuration
    max_iterations: int
    verbose: bool

    # Memory Configuration
    memory_dir: Path
    max_memory_messages: int

    # Error Handling Configuration
    max_retries: int
    retry_base_delay: float
    retry_max_delay: float
    circuit_breaker_threshold: int
    circuit_breaker_timeout: float
```

**Methods:**

##### `validate() -> None`

Validate all configuration values.

**Raises:** `ValueError` if validation fails

---

#### `load_config()`

Load configuration from environment variables.

**Returns:** AgentConfig instance

**Raises:** `ValueError` if required config missing

---

## Built-in Tools

### `calculator`

Safe mathematical expression evaluator.

```python
def calculator(expression: str) -> str
```

**Parameters:**
- `expression`: Mathematical expression to evaluate

**Returns:** Calculation result or error message

**Supported Operations:**
- Basic arithmetic: `+`, `-`, `*`, `/`, `//`, `%`, `**`
- Functions: `sqrt`, `sin`, `cos`, `tan`, `log`, `exp`, `abs`, `round`, `min`, `max`
- Constants: `pi`, `e`

**Examples:**
```python
calculator("2 + 2")  # "4"
calculator("sqrt(16)")  # "4.0"
calculator("sin(pi/2)")  # "1.0"
```

---

### `wikipedia`

Search Wikipedia for information.

```python
def wikipedia(query: str) -> str
```

**Parameters:**
- `query`: Topic to search for

**Returns:** Wikipedia summary and source URL

**Example:**
```python
wikipedia("Python programming")
# Returns summary and link
```

---

### `web_search`

Search the web using Serper API.

```python
def web_search(query: str) -> str
```

**Parameters:**
- `query`: Search query

**Returns:** Formatted search results

**Requires:** `SERPER_API_KEY` environment variable

**Example:**
```python
web_search("latest Python news")
# Returns search results with snippets
```

---

## CLI Commands

When running the interactive CLI (`python -m src.cli`):

| Command | Description |
|---------|-------------|
| `/help` | Show help message |
| `/tools` | List available tools |
| `/history` | Show conversation summary |
| `/clear` | Clear conversation history |
| `/save` | Save current conversation |
| `/load` | Load a previous conversation |
| `/list` | List saved conversations |
| `/verbose` | Toggle verbose mode |
| `/exit` | Exit the application |

---

## Type Definitions

### Common Types

```python
from typing import Dict, List, Any, Optional, Callable

# Tool function signature
ToolFunction = Callable[..., str]

# Message format for Anthropic API
AnthropicMessage = Dict[str, str]  # {"role": str, "content": str}

# Tool specification
ToolSpec = Dict[str, Any]  # Anthropic tool format
```

---

## Error Types

### `ErrorType` (Enum)

```python
class ErrorType(Enum):
    RETRYABLE = "retryable"        # Can retry
    NON_RETRYABLE = "non_retryable"  # Should not retry
    FATAL = "fatal"                 # Critical error
```

### `ErrorClassification`

```python
@dataclass
class ErrorClassification:
    error_type: ErrorType
    message: str
    should_retry: bool
    original_error: Exception
```

---

## Environment Variables

All configuration via environment variables:

| Variable | Type | Default | Description |
|----------|------|---------|-------------|
| `ANTHROPIC_API_KEY` | string | required | Anthropic API key |
| `SERPER_API_KEY` | string | optional | Serper API key |
| `ANTHROPIC_MODEL` | string | claude-sonnet-4-5-20250929 | Model to use |
| `MAX_TOKENS` | int | 4096 | Max tokens per response |
| `TEMPERATURE` | float | 0.7 | Response temperature |
| `MAX_ITERATIONS` | int | 10 | Max reasoning iterations |
| `VERBOSE` | bool | false | Enable verbose logging |
| `MEMORY_DIR` | string | ./conversations | Conversation storage |
| `MAX_MEMORY_MESSAGES` | int | 50 | Max messages in memory |
| `MAX_RETRIES` | int | 3 | Max retry attempts |
| `RETRY_BASE_DELAY` | float | 1.0 | Initial retry delay (s) |
| `RETRY_MAX_DELAY` | float | 60.0 | Max retry delay (s) |
| `CIRCUIT_BREAKER_THRESHOLD` | int | 5 | Failures before opening |
| `CIRCUIT_BREAKER_TIMEOUT` | float | 60.0 | Reset timeout (s) |

---

## Exception Handling

### Common Exceptions

- `ValueError`: Invalid configuration or parameters
- `FileNotFoundError`: Conversation file not found
- `Exception`: General errors (tool execution, API calls)

### Error Messages

All error messages follow the pattern:
```
"Error: <description>"
```

Tools return errors as strings rather than raising exceptions.

---

## Usage Patterns

### Basic Agent Usage

```python
from src.agent.react_agent import ReActAgent
from src.tools.registry import get_registry
from src.config.settings import load_config

config = load_config()
registry = get_registry()
agent = ReActAgent(config, registry)

response = agent.run("Your question here")
```

### Custom Tool Creation

```python
from src.tools.registry import register_tool

@register_tool(
    name="my_tool",
    description="Tool description",
    parameters={"param": {"type": "string", "description": "..."}}
)
def my_tool(param: str) -> str:
    return f"Result: {param}"
```

### Memory Management

```python
# Save conversation
agent.save_conversation("my_conv.json")

# Load conversation
agent.load_conversation("my_conv.json")

# Clear memory
agent.clear_memory()
```

---

For more detailed examples, see the `examples/` directory and other documentation files.
