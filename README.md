# ReAct Agent Framework

[![Python 3.11+](https://img.shields.io/badge/python-3.11+-blue.svg)](https://www.python.org/downloads/)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)
[![Code style: black](https://img.shields.io/badge/code%20style-black-000000.svg)](https://github.com/psf/black)

A production-ready AI agent framework implementing the ReAct (Reasoning and Acting) pattern with tool integration, conversation memory, and robust error handling.

## Features

- **ReAct Pattern**: Combines reasoning and acting for intelligent task completion
- **Tool System**: Extensible tool registry with easy decorator-based registration
- **Built-in Tools**:
  - Calculator: Safe mathematical expression evaluation
  - Wikipedia: Knowledge retrieval and fact-checking
  - Web Search: Real-time information via Serper API
- **Conversation Memory**: Persistent conversation storage and retrieval
- **Error Handling**: Retry logic with exponential backoff and circuit breaker
- **Interactive CLI**: User-friendly command-line interface
- **Type Safety**: Full type hints throughout the codebase
- **Comprehensive Tests**: 40+ tests with 80%+ coverage

## Quick Start

### Installation

1. Clone the repository:
```bash
git clone https://github.com/yourusername/react-agent-framework.git
cd react-agent-framework
```

2. Create a virtual environment:
```bash
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
```

3. Install dependencies:
```bash
pip install -r requirements.txt
```

4. Set up environment variables:
```bash
cp .env.example .env
# Edit .env with your API keys
```

### Configuration

Create a `.env` file with your API keys:

```env
ANTHROPIC_API_KEY=your_anthropic_api_key_here
SERPER_API_KEY=your_serper_api_key_here  # Optional for web search
```

### Usage

#### Interactive CLI

Launch the interactive command-line interface:

```bash
python -m src.cli
```

Available commands:
- `/help` - Show help information
- `/tools` - List available tools
- `/history` - Show conversation summary
- `/clear` - Clear conversation history
- `/save` - Save current conversation
- `/load` - Load a previous conversation
- `/list` - List saved conversations
- `/verbose` - Toggle verbose mode
- `/exit` - Exit the application

#### Programmatic Usage

```python
from src.agent.react_agent import ReActAgent
from src.tools.registry import get_registry
from src.tools import calculator, wikipedia, web_search
from src.config.settings import load_config

# Load configuration
config = load_config()

# Get tool registry
tool_registry = get_registry()

# Create agent
agent = ReActAgent(
    config=config,
    tool_registry=tool_registry
)

# Ask a question
response = agent.run("What is the capital of France?")
print(response)

# Save conversation
agent.save_conversation("my_conversation.json")
```

## Architecture

```
┌─────────────────────────────────────────────────────────────┐
│                         CLI Interface                        │
└────────────────────────┬────────────────────────────────────┘
                         │
                         v
┌─────────────────────────────────────────────────────────────┐
│                       ReAct Agent                            │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐     │
│  │   Memory     │  │ Tool Registry│  │Error Handler │     │
│  │  Management  │  │              │  │              │     │
│  └──────────────┘  └──────────────┘  └──────────────┘     │
└────────────────────────┬────────────────────────────────────┘
                         │
                         v
┌─────────────────────────────────────────────────────────────┐
│                        Tools Layer                           │
│  ┌──────────┐  ┌──────────┐  ┌──────────┐                 │
│  │Calculator│  │Wikipedia │  │WebSearch │  [Custom Tools]  │
│  └──────────┘  └──────────┘  └──────────┘                 │
└─────────────────────────────────────────────────────────────┘
```

See [docs/architecture.md](docs/architecture.md) for detailed architecture documentation.

## Creating Custom Tools

Create custom tools using the decorator pattern:

```python
from src.tools.registry import register_tool

@register_tool(
    name="my_tool",
    description="Description of what your tool does",
    parameters={
        "param1": {
            "type": "string",
            "description": "Description of param1"
        }
    }
)
def my_tool(param1: str) -> str:
    """Your tool implementation."""
    result = do_something(param1)
    return str(result)
```

See [docs/adding_tools.md](docs/adding_tools.md) for a complete guide.

## Examples

The `examples/` directory contains:

- **basic_usage.py**: Simple example demonstrating core functionality
- **custom_tool.py**: How to create and register custom tools
- **conversation_demo.py**: Multi-turn conversation with memory

Run examples:
```bash
python examples/basic_usage.py
python examples/custom_tool.py
python examples/conversation_demo.py
```

## Testing

Run the test suite:

```bash
# Run all tests
pytest

# Run with coverage
pytest --cov=src --cov-report=html

# Run specific test file
pytest tests/test_tools.py -v
```

## Project Structure

```
agent-framework/
├── src/
│   ├── agent/
│   │   ├── react_agent.py      # Core ReAct implementation
│   │   ├── memory.py           # Conversation memory
│   │   └── error_handler.py    # Error handling & retry logic
│   ├── tools/
│   │   ├── registry.py         # Tool management system
│   │   ├── calculator.py       # Math evaluation tool
│   │   ├── wikipedia.py        # Wikipedia search tool
│   │   └── web_search.py       # Web search tool
│   ├── config/
│   │   └── settings.py         # Configuration management
│   └── cli.py                  # Interactive CLI
├── tests/
│   ├── test_agent.py           # Agent tests
│   ├── test_tools.py           # Tool tests
│   ├── test_memory.py          # Memory tests
│   └── test_error_handling.py  # Error handling tests
├── examples/                   # Usage examples
├── docs/                       # Documentation
├── .env.example               # Environment template
├── README.md                  # This file
├── requirements.txt           # Dependencies
└── setup.py                   # Package setup
```

## Requirements

- Python 3.11+
- anthropic
- python-dotenv
- pytest (for testing)
- pytest-cov (for coverage)

## Configuration Options

All configuration options can be set via environment variables:

| Variable | Description | Default |
|----------|-------------|---------|
| `ANTHROPIC_API_KEY` | Anthropic API key (required) | - |
| `SERPER_API_KEY` | Serper API key for web search | - |
| `ANTHROPIC_MODEL` | Claude model to use | claude-sonnet-4-5-20250929 |
| `MAX_TOKENS` | Maximum tokens per response | 4096 |
| `TEMPERATURE` | Response temperature (0-1) | 0.7 |
| `MAX_ITERATIONS` | Max agent reasoning iterations | 10 |
| `VERBOSE` | Enable verbose logging | false |
| `MEMORY_DIR` | Directory for saved conversations | ./conversations |
| `MAX_MEMORY_MESSAGES` | Max messages to keep in memory | 50 |
| `MAX_RETRIES` | Maximum retry attempts | 3 |
| `RETRY_BASE_DELAY` | Initial retry delay (seconds) | 1.0 |
| `RETRY_MAX_DELAY` | Maximum retry delay (seconds) | 60.0 |
| `CIRCUIT_BREAKER_THRESHOLD` | Failures before circuit opens | 5 |
| `CIRCUIT_BREAKER_TIMEOUT` | Circuit reset timeout (seconds) | 60.0 |

## Contributing

Contributions are welcome! Please:

1. Fork the repository
2. Create a feature branch
3. Add tests for new functionality
4. Ensure all tests pass
5. Submit a pull request

## License

MIT License - see LICENSE file for details.

## Acknowledgments

- Built with [Anthropic Claude](https://www.anthropic.com/)
- Web search powered by [Serper API](https://serper.dev/)
- Inspired by the ReAct paper: [Yao et al., 2022](https://arxiv.org/abs/2210.03629)

## Contact

For questions or feedback, please open an issue on GitHub.

---

**Note**: This is a portfolio project demonstrating professional software engineering practices for AI agent development.
