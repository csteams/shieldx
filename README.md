
---

# ShieldX

[![PyPI version](https://img.shields.io/pypi/v/shieldx.svg)](https://pypi.org/project/shieldx/)
[![Python versions](https://img.shields.io/pypi/pyversions/shieldx.svg)](https://pypi.org/project/shieldx/)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)

**LLM validation and safety framework**

ShieldX is a lightweight, fast, and extensible guardrails framework for LLMs. Validate, sanitize, and control your LLM outputs with a simple, pluggable API.

---

## Table of Contents

- [Features](#features)
- [Installation](#installation)
- [Quick Start](#quick-start)
  - [Python API](#python-api)
  - [CLI](#cli)
- [Usage](#usage)
  - [Built-in Validators](#built-in-validators)
  - [Creating Custom Validators](#creating-custom-validators)
  - [Chaining Validators](#chaining-validators)
  - [Auto-Repair](#auto-repair)
  - [Stop on Failure](#stop-on-failure)
- [CLI Reference](#cli-reference)
- [Examples](#examples)
- [Development](#development)
  - [Prerequisites](#prerequisites)
  - [Setup](#setup)
  - [Project Structure](#project-structure)
  - [Running Tests](#running-tests)
  - [Linting & Formatting](#linting--formatting)
  - [Type Checking](#type-checking)
- [Contributing](#contributing)
- [Roadmap](#roadmap)
- [License](#license)

---

## Features

- **Simple & Intuitive API** - Get started in minutes with a clean, fluent interface
- **Pluggable Validators** - Length, PII, JSON, Regex, and more out of the box
- **Auto-Repair** - Automatically clean and fix failed outputs when possible
- **Zero Core Dependencies** - Lightweight, no bloat
- **CLI Included** - Validate from the terminal with beautiful output
- **Extensible** - Easy to write custom validators
- **Type Safe** - Full type hints for better developer experience
- **Production Ready** - Battle-tested patterns, ready for real workloads

---

## Installation

### From PyPI (recommended)

```bash
# Core only
pip install shieldx

# With CLI (recommended for most users)
pip install "shieldx[cli]"

# With OpenAI support
pip install "shieldx[openai]"

# Everything
pip install "shieldx[all]"
```

### From Source

```bash
# Clone the repository
git clone https://github.com/yourname/shieldx.git
cd shieldx

# Install in editable mode with dev dependencies
pip install -e ".[dev]"
```

---

## Quick Start

### Python API

The simplest way to get started:

```python
from shieldx import Shield, LengthValidator, PIIValidator

# Create a shield
shield = (
    Shield()
    .add(LengthValidator(min_len=5, max_len=500))
    .add(PIIValidator())
)

# Validate some text
result = shield("Contact me at john.doe@example.com for more info")

# Check the result
if result.is_valid:
    print("All good!")
    print(result.final_value)
else:
    print("Validation failed!")
    print(f"Errors: {result.get_errors()}")
    print(f"Repaired: {result.final_value}")
    # Output: "Contact me at [REDACTED] for more info"
```

### CLI

ShieldX also comes with a powerful CLI:

```bash
# Basic validation
shieldx validate "Hello world" --min-length 5

# Check for PII
shieldx validate "john.doe@example.com" --pii

# Validate JSON
shieldx validate '{"name": "Alice", "age": 30}' --json

# With required keys
shieldx validate '{"name": "Alice"}' --json --required-key name --required-key email

# Using run command (same as validate)
shieldx run "Call me at 555-123-4567" --pii

# Show version
shieldx --version

# Get help
shieldx --help
shieldx validate --help
```

**Example output:**

```bash
$ shieldx validate "john.doe@example.com" --pii
FAIL
  - PII detected: email
Repaired: [REDACTED]
```

---

## Usage

### Built-in Validators

| Validator | Description | Example |
|------------|-------------|---------|
| `LengthValidator` | Enforces minimum and maximum string length | `LengthValidator(min_len=5, max_len=100)` |
| `RegexValidator` | Validates against a regex pattern | `RegexValidator(r"\d{3}-\d{3}-\d{4}")` |
| `PIIValidator` | Detects and redacts PII (emails, phones, SSNs) | `PIIValidator(redact=True)` |
| `JSONValidator` | Validates JSON syntax (optionally parses) | `JSONValidator(parse=True)` |
| `RequiredKeysValidator` | Ensures required keys exist in JSON objects | `RequiredKeysValidator(["name", "email"])` |

---

### Creating Custom Validators

It's easy to create your own validators:

```python
from shieldx import Validator
from shieldx.models.result import ValidationResult


class NoProfanityValidator(Validator):
    name = "NoProfanityValidator"
    
    BAD_WORDS = {"bad", "evil", "terrible"}
    
    def validate(self, value):
        if not isinstance(value, str):
            return ValidationResult(
                validator_name=self.name,
                is_valid=True,
                value=value,
            )
        
        text_lower = value.lower()
        found = [w for w in self.BAD_WORDS if w in text_lower]
        
        if found:
            # Simple repair
            cleaned = value
            for w in found:
                cleaned = cleaned.replace(w, "[CENSORED]")
            
            return ValidationResult(
                validator_name=self.name,
                is_valid=False,
                value=value,
                error_message=f"Profanity detected: {', '.join(found)}",
                fixed_value=cleaned,
            )
        
        return ValidationResult(
            validator_name=self.name,
            is_valid=True,
            value=value,
        )


# Use it
from shieldx import Shield

shield = Shield().add(NoProfanityValidator())
result = shield("This is a bad idea")
print(result.final_value)  # "This is a [CENSORED] idea"
```

---

### Chaining Validators

Validators run in order. The output of one can affect the next (when auto-repair is enabled):

```python
from shieldx import Shield, LengthValidator, PIIValidator, JSONValidator

shield = (
    Shield()
    .add(LengthValidator(min_len=1, max_len=1000))  # First check length
    .add(PIIValidator())  # Then redact PII
    .add(JSONValidator())  # Then validate JSON
)

result = shield('{"name": "John", "email": "john@test.com"}')
```

---

### Auto-Repair

By default, ShieldX will automatically apply repairs when a validator provides a `fixed_value`:

```python
from shieldx import Shield, PIIValidator

# Auto-repair enabled (default)
shield = Shield(auto_repair=True)
shield.add(PIIValidator())

result = shield("john@example.com")
print(result.final_value)  # "[REDACTED]"

# Auto-repair disabled
shield = Shield(auto_repair=False)
shield.add(PIIValidator())

result = shield("john@example.com")
print(result.final_value)  # "john@example.com" (original, even though invalid)
```

---

### Stop on Failure

Stop validation immediately when the first validator fails:

```python
from shieldx import Shield, LengthValidator, PIIValidator

# Stop on first failure
shield = Shield(stop_on_failure=True)
shield.add(LengthValidator(max_len=5))  # Fails quickly
shield.add(PIIValidator())  # Never runs

result = shield("This is a very long text with john@example.com")
print(len(result.results))  # 1 (only LengthValidator ran)
```

---

## CLI Reference

### Global Options

| Option | Description |
|--------|-------------|
| `--version`, `-v` | Show version and exit |
| `--help`, `-h` | Show help message |

### `shieldx validate` / `shieldx run`

Validate text or JSON.

**Arguments:**

| Argument | Description | Required |
|----------|-------------|----------|
| `text` | Text or JSON to validate | Yes |

**Options:**

| Option | Type | Description |
|--------|------|-------------|
| `--text` | str | Alternative way to pass text |
| `--min-length` | int | Minimum length requirement |
| `--max-length` | int | Maximum length requirement |
| `--pii` | flag | Check for PII (emails, phones, SSNs) |
| `--json` | flag | Validate as JSON |
| `--regex` | str | Validate against regex pattern |
| `--required-key` | str | Required key in JSON (can be used multiple times) |
| `--no-repair` | flag | Disable auto-repair |

**Examples:**

```bash
# Length validation
shieldx validate "Hello" --min-length 1 --max-length 10

# PII detection
shieldx validate "Contact john@example.com" --pii

# JSON validation
shieldx validate '{"name":"Alice"}' --json

# JSON with required keys
shieldx validate '{"name":"Alice"}' --json --required-key name --required-key email

# Combined
shieldx validate '{"email":"test@test.com"}' --json --pii --required-key email
```

---

## Examples

Check out the `examples/` directory for more complete examples:

```bash
# Run basic example
python examples/basic.py

# More examples coming soon!
```

---

## Development

### Prerequisites

- Python 3.9 or higher
- Git

### Setup

1. **Clone the repository**

   ```bash
   git clone https://github.com/yourname/shieldx.git
   cd shieldx
   ```

2. **Create a virtual environment** (recommended)

   ```bash
   # Using venv
   python -m venv venv
   source venv/bin/activate  # On Windows: venv\Scripts\activate

   # Or using uv
   uv venv
   source .venv/bin/activate  # On Windows: .venv\Scripts\activate
   ```

3. **Install in editable mode with dev dependencies**

   ```bash
   pip install -e ".[dev]"
   ```

That's it! You're ready to develop.

---

### Project Structure

```
shieldx/
├── shieldx/                    # Main package
│   ├── cli/                    # CLI commands
│   │   ├── commands/           # Command implementations
│   │   ├── ui.py               # UI utilities (Rich, banners)
│   │   └── main.py             # CLI entrypoint
│   ├── config/                 # Configuration
│   ├── exceptions/             # Custom exceptions
│   ├── llm/                    # LLM integrations
│   ├── models/                 # Data models
│   ├── prompt/                 # Prompt templates
│   ├── retry/                  # Retry logic
│   ├── schema/                 # Schema definitions
│   ├── utils/                  # Utilities
│   ├── validators/             # Built-in validators
│   ├── runner.py               # Runner utilities
│   ├── shield.py               # Main Shield class
│   ├── version.py              # Version
│   └── __init__.py             # Package exports
├── dashboard/                  # Web dashboard (future)
├── docs/                       # Documentation
├── examples/                   # Example scripts
├── platform/                   # Platform services (future)
├── scripts/                    # Utility scripts
├── tests/                      # Test suite
├── validator-marketplace/      # Validator marketplace (future)
├── LICENSE                     # License
├── pyproject.toml              # Project configuration
└── README.md                   # This file
```

---

### Running Tests

```bash
# Run all tests
pytest

# Run with coverage
pytest --cov=shieldx --cov-report=term-missing

# Run specific test file
pytest tests/test_shield.py

# Run specific test
pytest tests/test_shield.py::test_clean_passes

# Run with verbose output
pytest -v
```

---

### Linting & Formatting

We use [Ruff](https://github.com/astral-sh/ruff) for linting and formatting.

```bash
# Check for linting issues
ruff check .

# Fix linting issues automatically
ruff check . --fix

# Format code
ruff format .

# Check formatting without making changes
ruff format . --check
```

---

### Type Checking

We use [mypy](https://mypy.readthedocs.io/) for static type checking.

```bash
# Run type checking
mypy shieldx

# Run with more verbose output
mypy shieldx --show-error-codes
```

---

## Contributing

We love contributions! Whether it's bug fixes, new features, or improved documentation, your help is welcome.

### How to Contribute

1. **Fork the repository**
2. **Create a feature branch** (`git checkout -b feature/amazing-feature`)
3. **Make your changes**
4. **Run tests** (`pytest`)
5. **Run linters** (`ruff check . && ruff format .`)
6. **Run type checks** (`mypy shieldx`)
7. **Commit your changes** (`git commit -m 'Add amazing feature'`)
8. **Push to the branch** (`git push origin feature/amazing-feature`)
9. **Open a Pull Request**

### Development Guidelines

- Write tests for new features
- Follow the existing code style (Ruff will help)
- Add type hints where possible
- Update documentation as needed
- Keep commits focused and atomic

---

## Roadmap

- [x] Core Shield class
- [x] Basic validators (Length, Regex, PII, JSON)
- [x] CLI with beautiful UI
- [x] Auto-repair
- [ ] Async support
- [ ] More validators (Toxicity, Hallucination, Schema)
- [ ] LLM-as-judge validators
- [ ] Retry strategies
- [ ] Web dashboard
- [ ] Validator marketplace
- [ ] LangChain integration
- [ ] LlamaIndex integration
- [ ] Streaming support
- [ ] Performance optimizations

---

## License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

---

## Acknowledgments

- Inspired by [Guardrails AI](https://github.com/guardrails-ai/guardrails)
- Built with [Typer](https://typer.tiangolo.com/), [Rich](https://rich.readthedocs.io/), and [pyfiglet](https://github.com/pwaller/pyfiglet)
- Thanks to all contributors

---

**Made with ❤️ by the ShieldX team**

For questions, issues, or suggestions, please [open an issue](https://github.com/yourname/shieldx/issues).