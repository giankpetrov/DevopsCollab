# Antigravity Development Setup Guide

Complete guide to set up the Antigravity workspace template for development with security tools enabled.

## Prerequisites

- Python 3.10+ (3.12+ recommended)
- Git
- Docker (for container development)

## Step 1: Clone the Repository

```bash
git clone https://github.com/study8677/antigravity-workspace-template.git
cd antigravity-workspace-template
```

## Step 2: Create Virtual Environment

```bash
# Create virtual environment
python -m venv venv

# Activate it
# On Linux/Mac:
source venv/bin/activate

# On Windows:
venv\Scripts\activate
```

## Step 3: Install Development Dependencies

```bash
# Install all dependencies including security tools
pip install -r requirements-dev.txt

# Install CLI in development mode
cd cli
pip install -e .
cd ..
```

## Step 4: Setup Pre-Commit Hooks

```bash
# Install pre-commit hooks
pre-commit install

# Run on all files to verify
pre-commit run --all-files
```

## Step 5: Configure Environment

```bash
# Copy example configuration
cp .env.example .env

# Edit with your API keys (don't commit this!)
# Linux/Mac:
nano .env

# Windows:
notepad .env
```

**Required environment variables:**
- `GOOGLE_API_KEY` - Get from [Google AI Studio](https://makersuite.google.com/app/apikey)
- `OPENAI_API_KEY` - (Optional) Get from [OpenAI](https://platform.openai.com/api-keys)

## Step 6: Verify Installation

```bash
# Test CLI installation
ag --version

# Test core agent
cd engine
python -c "from src.config import settings; print(f'✓ Config loaded: {settings.AGENT_NAME}')"
cd ..

# Run tests
pytest engine/tests/ -v
```

## Step 7: Setup IDE Integration

### VS Code / Cursor / Windsurf

1. Open project in IDE
2. IDE will auto-discover `.cursorrules` and `.context/` files
3. Use `.antigravity/rules.md` for Antigravity IDE

### PyCharm

1. Open project
2. Set Python interpreter to `./venv/python`
3. Enable linting: Settings → Tools → Python Integrated Tools
4. Mark `engine/src` as Sources Root

## Development Workflows

### Running Security Checks

```bash
# Run all security checks
bandit -r engine/ cli/ -f json > bandit-report.json
safety check --json > safety-report.json
pre-commit run --all-files

# Run specific tool
bandit -r engine/src/tools/
safety check
```

### Running Tests

```bash
# Run all tests
pytest engine/tests/ -v

# Run with coverage
pytest engine/tests/ --cov=engine/src --cov-report=html

# Run specific test
pytest engine/tests/test_agent.py::test_validate_task -v
```

### Running the Agent Locally

```bash
# With default task
cd engine
python agent.py

# With custom task
python agent.py "What is 2+2?"

# With workspace path
python agent.py --workspace ~/myproject "Analyze my code"

# Using CLI
ag start-engine --workspace . "Your task"
```

### Code Formatting

```bash
# Format code with Black
black engine/ cli/

# Check imports with isort
isort engine/ cli/

# Lint with flake8
flake8 engine/ cli/ --max-line-length=100
```

## File Structure for Development

```
antigravity-workspace-template/
├── venv/                          # Virtual environment (git-ignored)
├── .env                           # Your configuration (git-ignored)
├── .env.example                   # Configuration template
├── .gitignore                     # Git ignore rules
├── .pre-commit-config.yaml        # Pre-commit hooks
├── .bandit                        # Bandit security config
├── requirements-dev.txt           # Dev dependencies
├── engine/
│   ├── requirements.txt           # Production dependencies (pinned)
│   ├── src/
│   │   ├── agent.py             # Main agent entry point
│   │   ├── config.py            # Configuration with validators
│   │   ├── audit_logger.py      # Audit logging (NEW)
│   │   ├── rate_limiter.py      # Rate limiting (NEW)
│   │   ├── tools/               # Tool implementations
│   │   ├── sandbox/             # Code execution sandbox
│   │   ├── skills/              # Agent skills
│   │   └── agents/              # Specialist agents
│   └── tests/
├── cli/
│   ├── pyproject.toml            # CLI configuration (pinned deps)
│   └── src/ag_cli/
│       ├── cli.py               # CLI with path validation
│       └── templates/
└── docs/
```

## Security Checklist Before Committing

```bash
# 1. Run all security checks
bandit -r engine/ cli/
safety check
pre-commit run --all-files

# 2. Verify .env is not staged
git status | grep ".env"

# 3. Run tests
pytest engine/tests/

# 4. Check for secrets
truffleHog filesystem .

# 5. View what you're committing
git diff --cached

# 6. Commit only when all checks pass
git add <files>
git commit -m "Your commit message"
```

## Common Development Tasks

### Adding a New Tool

```python
# engine/src/tools/my_new_tool.py
def my_new_function(param1: str) -> str:
    """
    Description of what this tool does.

    Args:
        param1: Description of parameter

    Returns:
        Result description
    """
    # Validate input
    if not param1:
        return "Error: param1 required"

    # Implement logic
    result = param1.upper()

    # Log execution (recommended)
    from src.audit_logger import get_audit_logger
    get_audit_logger().log_tool_execution("my_new_function", True, 10.5)

    return result
```

Tool will be auto-discovered by the agent!

### Adding a New Test

```python
# engine/tests/test_my_tool.py
import pytest
from src.tools.my_new_tool import my_new_function

def test_my_new_function():
    """Test my_new_function with valid input."""
    result = my_new_function("hello")
    assert result == "HELLO"

def test_my_new_function_invalid():
    """Test my_new_function with invalid input."""
    result = my_new_function("")
    assert "Error" in result
```

Run with: `pytest engine/tests/test_my_tool.py -v`

### Debugging

```bash
# Run with Python debugger
python -m pdb engine/agent.py "your task"

# Or use IPython for interactive debugging
ipython
> from src.agent import GeminiAgent
> agent = GeminiAgent()
> agent.run("test task")

# View logs
tail -f artifacts/logs/audit-*.jsonl

# Check configuration
python -c "from src.config import settings; print(settings)"
```

## Troubleshooting

### Issue: Import errors after virtual environment setup

```bash
# Reinstall packages
pip install --upgrade pip
pip install -r requirements-dev.txt -r engine/requirements.txt

# Verify Python path
python -c "import sys; print('\n'.join(sys.path))"
```

### Issue: Pre-commit hooks failing

```bash
# Skip hooks temporarily (not recommended)
git commit --no-verify

# Fix specific hook issues
pre-commit run <hook-id> --all-files

# Update hooks
pre-commit autoupdate
```

### Issue: API key validation failing

```bash
# Check .env file exists and is readable
cat .env

# Check specific variable
python -c "import os; from dotenv import load_dotenv; load_dotenv(); print(os.getenv('GOOGLE_API_KEY', 'NOT SET'))"

# Verify configuration loads
python -c "from src.config import settings; print(f'API Key configured: {bool(settings.GOOGLE_API_KEY)}')"
```

### Issue: Tests failing

```bash
# Run with verbose output
pytest engine/tests/ -vv

# Run with print statements
pytest engine/tests/ -s

# Run specific failing test
pytest engine/tests/test_specific.py::test_function -vv

# Check test coverage
pytest engine/tests/ --cov=engine/src --cov-report=term-missing
```

## Next Steps

1. **Read the architecture:** See `docs/en/PHILOSOPHY.md`
2. **Understand security:** Review `SECURITY.md` and `SECURITY_ASSESSMENT.md`
3. **Run first task:** `python agent.py "What's a quick sort algorithm?"`
4. **Build a custom tool:** Create tool in `engine/src/tools/`
5. **Deploy safely:** Follow `SECURITY_CHECKLIST.md`

## Getting Help

- **Questions?** See docs in `docs/en/`
- **Issues?** Check `artifacts/logs/` for audit trail
- **Security concerns?** See `SECURITY.md` for incident reporting

## Development Commands Reference

```bash
# Setup
python -m venv venv && source venv/bin/activate
pip install -r requirements-dev.txt
pre-commit install

# Security
bandit -r engine/ cli/
safety check
pre-commit run --all-files

# Testing
pytest engine/tests/ -v
pytest engine/tests/ --cov=engine/src

# Code quality
black engine/ cli/
flake8 engine/ cli/
isort engine/ cli/

# Running
python agent.py "task"
ag start-engine "task"

# Debugging
tail -f artifacts/logs/audit-*.jsonl
python -m pdb engine/agent.py "task"
```

---

**Last Updated:** 2026-03-13
**Version:** 1.0
