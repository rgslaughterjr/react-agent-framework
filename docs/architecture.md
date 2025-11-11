## Architecture

This document describes the architecture of the ReAct Agent Framework.

## Overview

The ReAct Agent Framework is built with a modular, layered architecture that separates concerns and promotes maintainability and extensibility.

## System Architecture

```
┌─────────────────────────────────────────────────────────────────┐
│                          User Interface                          │
│                     (CLI / Programmatic API)                     │
└────────────────────────────┬────────────────────────────────────┘
                             │
                             v
┌─────────────────────────────────────────────────────────────────┐
│                         ReAct Agent Core                         │
│                                                                   │
│  ┌────────────────┐  ┌────────────────┐  ┌─────────────────┐  │
│  │ Conversation   │  │  Tool Registry │  │ Error Handler   │  │
│  │ Memory Manager │  │  & Executor    │  │ & Circuit       │  │
│  │                │  │                │  │ Breaker         │  │
│  └────────────────┘  └────────────────┘  └─────────────────┘  │
│                                                                   │
│  ┌──────────────────────────────────────────────────────────┐  │
│  │              Agent Reasoning Loop (ReAct)                 │  │
│  │  1. Receive Input                                         │  │
│  │  2. Think (Reasoning)                                     │  │
│  │  3. Act (Tool Use) if needed                             │  │
│  │  4. Observe Results                                       │  │
│  │  5. Repeat or Respond                                     │  │
│  └──────────────────────────────────────────────────────────┘  │
└────────────────────────────┬────────────────────────────────────┘
                             │
                             v
┌─────────────────────────────────────────────────────────────────┐
│                        Tools & Services                          │
│                                                                   │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐         │
│  │  Calculator  │  │  Wikipedia   │  │  Web Search  │  [...]   │
│  │              │  │              │  │  (Serper)    │          │
│  └──────────────┘  └──────────────┘  └──────────────┘         │
└────────────────────────────┬────────────────────────────────────┘
                             │
                             v
┌─────────────────────────────────────────────────────────────────┐
│                       External Services                          │
│                                                                   │
│     Anthropic API          Wikipedia API          Serper API     │
└─────────────────────────────────────────────────────────────────┘
```

## Core Components

### 1. ReAct Agent (`src/agent/react_agent.py`)

The central component that implements the ReAct (Reasoning and Acting) pattern.

**Responsibilities:**
- Orchestrate the reasoning loop
- Manage communication with the Anthropic API
- Execute tool calls based on model decisions
- Handle iteration limits and termination conditions

**Key Methods:**
- `run(user_input)`: Main entry point for processing user queries
- `_execute_agent_loop(messages)`: Core reasoning loop implementation
- `_make_api_call(messages)`: API communication with retry logic

**Design Patterns:**
- **Strategy Pattern**: Tools are interchangeable strategies for different actions
- **Template Method**: Agent loop defines the skeleton, tools provide specific implementations

### 2. Conversation Memory (`src/agent/memory.py`)

Manages conversation history with persistence capabilities.

**Responsibilities:**
- Store conversation messages
- Persist conversations to JSON files
- Load previous conversations
- Manage memory limits with automatic trimming
- Provide conversation metadata

**Key Classes:**
- `Message`: Represents a single conversation message
- `ConversationMetadata`: Metadata about conversations
- `ConversationMemory`: Main memory management class

**Features:**
- Automatic message trimming when exceeding limits
- JSON serialization/deserialization
- Timestamp tracking
- Conversation title and tagging support

### 3. Tool Registry (`src/tools/registry.py`)

Manages tool registration and execution.

**Responsibilities:**
- Register tools with metadata
- Convert tool specifications to Anthropic API format
- Execute tools with error handling
- Provide tool discovery and listing

**Key Classes:**
- `Tool`: Represents a single tool with metadata
- `ToolRegistry`: Central registry for all tools

**Design Pattern:**
- **Registry Pattern**: Centralized registration and lookup
- **Decorator Pattern**: `@register_tool` decorator for easy registration

**Tool Specification Format:**
```python
{
    "name": "tool_name",
    "description": "What the tool does",
    "input_schema": {
        "type": "object",
        "properties": {
            "param": {"type": "string", "description": "..."}
        },
        "required": ["param"]
    }
}
```

### 4. Error Handling (`src/agent/error_handler.py`)

Provides robust error handling with retry logic and circuit breaker.

**Components:**

#### Error Classifier
Classifies errors into categories:
- **Retryable**: Network errors, timeouts, rate limits
- **Non-retryable**: Authentication, invalid input, not found
- **Fatal**: Critical system errors

#### Retry Handler
Implements exponential backoff for retryable errors:
- Configurable max retries
- Exponential backoff with jitter
- Maximum delay cap

**Formula**: `delay = min(base_delay * (2 ^ attempt), max_delay)`

#### Circuit Breaker
Prevents cascading failures:
- Tracks failure count
- Opens circuit after threshold
- Attempts reset after timeout
- Half-open state for testing recovery

**States:**
1. **Closed**: Normal operation
2. **Open**: Blocking all calls
3. **Half-Open**: Testing if service recovered

### 5. Configuration Management (`src/config/settings.py`)

Centralized configuration using environment variables.

**Features:**
- Type-safe configuration with dataclasses
- Environment variable loading
- .env file support
- Validation on initialization
- Default values

**Benefits:**
- Single source of truth
- Easy to test with mock configs
- Environment-specific configurations

## Data Flow

### Typical Request Flow

```
1. User Input
   │
   ├─> CLI receives input
   │
   ├─> Agent.run(input)
   │   │
   │   ├─> Add to memory
   │   │
   │   ├─> Enter reasoning loop
   │   │   │
   │   │   ├─> API call with retry logic
   │   │   │   │
   │   │   │   ├─> Circuit breaker check
   │   │   │   │
   │   │   │   └─> Anthropic API request
   │   │   │
   │   │   ├─> Process response
   │   │   │   │
   │   │   │   ├─> If tool_use:
   │   │   │   │   ├─> Execute tool
   │   │   │   │   ├─> Get result
   │   │   │   │   └─> Continue loop
   │   │   │   │
   │   │   │   └─> If end_turn:
   │   │   │       └─> Return response
   │   │   │
   │   │   └─> Check iteration limit
   │   │
   │   ├─> Add response to memory
   │   │
   │   └─> Return final response
   │
   └─> Display to user
```

### Tool Execution Flow

```
1. Model decides to use tool
   │
   ├─> Extract tool name and parameters
   │
   ├─> Registry.execute_tool(name, **params)
   │   │
   │   ├─> Validate tool exists
   │   │
   │   ├─> Execute with error handling
   │   │   │
   │   │   ├─> Try tool function
   │   │   │
   │   │   └─> Catch and classify errors
   │   │
   │   └─> Return result string
   │
   ├─> Format as tool_result
   │
   └─> Continue agent loop
```

## Design Principles

### 1. Separation of Concerns
Each component has a single, well-defined responsibility:
- Agent: Orchestration and reasoning
- Memory: Conversation storage
- Tools: Specific capabilities
- Error Handler: Reliability

### 2. Extensibility
New tools can be added without modifying core code:
```python
@register_tool(...)
def my_new_tool(...):
    ...
```

### 3. Testability
Components are designed for easy testing:
- Dependency injection
- Mock-friendly interfaces
- No global state (except tool registry)

### 4. Type Safety
Full type hints enable:
- Better IDE support
- Earlier error detection
- Self-documenting code

### 5. Configuration as Code
Environment-based configuration:
- No hardcoded values
- Easy to change per environment
- Validated at startup

## Error Handling Strategy

### Layered Error Handling

```
┌─────────────────────────────────────────┐
│  Application Layer (CLI)                │
│  - User-friendly error messages         │
│  - Graceful degradation                 │
└─────────────────┬───────────────────────┘
                  │
┌─────────────────▼───────────────────────┐
│  Agent Layer                            │
│  - Catch and log errors                 │
│  - Attempt recovery                     │
│  - Return error responses               │
└─────────────────┬───────────────────────┘
                  │
┌─────────────────▼───────────────────────┐
│  Error Handler Layer                    │
│  - Retry with backoff                   │
│  - Circuit breaker protection           │
│  - Error classification                 │
└─────────────────┬───────────────────────┘
                  │
┌─────────────────▼───────────────────────┐
│  Tool/Service Layer                     │
│  - Tool-specific error handling         │
│  - Validation errors                    │
└─────────────────────────────────────────┘
```

### Error Recovery Strategies

1. **Retry**: Transient errors (network, rate limits)
2. **Circuit Breaker**: Persistent service failures
3. **Fallback**: Alternative tools or degraded functionality
4. **User Notification**: Clear error messages

## Security Considerations

### 1. Safe Expression Evaluation
Calculator uses AST-based evaluation:
- No `eval()` or `exec()`
- Whitelist of allowed operations
- No access to Python internals

### 2. API Key Management
- Keys stored in environment variables
- Never logged or exposed
- Validated at startup

### 3. Input Validation
- Tool parameters validated
- Type checking throughout
- Sanitization of user inputs

### 4. Resource Limits
- Maximum iterations to prevent infinite loops
- Memory limits to prevent overflow
- Timeout on external API calls

## Performance Considerations

### 1. Memory Management
- Automatic trimming of old messages
- Configurable memory limits
- Efficient JSON serialization

### 2. API Efficiency
- Batch tool results in single messages
- Minimize API calls through caching
- Circuit breaker prevents wasted calls

### 3. Tool Execution
- Tools execute synchronously (could be async)
- Timeout protection
- Parallel tool calls (future enhancement)

## Future Enhancements

### Potential Improvements

1. **Async/Await Support**
   - Non-blocking tool execution
   - Parallel tool calls
   - Better performance for I/O-bound operations

2. **Streaming Responses**
   - Real-time output display
   - Better user experience
   - Lower perceived latency

3. **Tool Chaining**
   - Automatic composition of tools
   - More complex workflows
   - Higher-level abstractions

4. **Persistent State**
   - Database backend for conversations
   - User profiles and preferences
   - Analytics and metrics

5. **Multi-Agent Systems**
   - Agent collaboration
   - Specialized agents for different domains
   - Agent orchestration

## Conclusion

The ReAct Agent Framework architecture prioritizes:
- **Modularity**: Easy to understand and modify
- **Extensibility**: Simple to add new capabilities
- **Reliability**: Robust error handling
- **Maintainability**: Clean code with good practices
- **Testability**: Comprehensive test coverage

This design supports both current requirements and future enhancements while maintaining code quality and professional standards.
