# Contributing to Lasier

First off, thank you for considering contributing to Lasier! It's people like you that make Lasier such a great tool.

## Table of Contents

- [Code of Conduct](#code-of-conduct)
- [How Can I Contribute?](#how-can-i-contribute)
- [Development Setup](#development-setup)
- [Development Workflow](#development-workflow)
- [Coding Standards](#coding-standards)
- [Testing Guidelines](#testing-guidelines)
- [Commit Messages](#commit-messages)
- [Pull Request Process](#pull-request-process)
- [Release Process](#release-process)

## Code of Conduct

This project and everyone participating in it is governed by a code of conduct. By participating, you are expected to uphold this code. Please report unacceptable behavior to the project maintainers.

## How Can I Contribute?

### Reporting Bugs

Before creating bug reports, please check the existing issues to avoid duplicates. When you create a bug report, include as many details as possible:

- **Use a clear and descriptive title**
- **Describe the exact steps to reproduce the problem**
- **Provide specific examples** (code snippets, configurations, etc.)
- **Describe the behavior you observed** and what you expected
- **Include your environment details** (Python version, OS, dependency versions)

### Suggesting Enhancements

Enhancement suggestions are tracked as GitHub issues. When creating an enhancement suggestion, include:

- **Use a clear and descriptive title**
- **Provide a detailed description** of the suggested enhancement
- **Explain why this enhancement would be useful**
- **Provide examples** of how it would be used

### Your First Code Contribution

Unsure where to begin? You can start by looking through `good-first-issue` and `help-wanted` issues:

- **Good first issues** - issues that should only require a few lines of code
- **Help wanted issues** - issues that are a bit more involved

### Pull Requests

- Fill in the required template
- Follow the [coding standards](#coding-standards)
- Include tests for new functionality
- Update documentation as needed
- Ensure all tests pass

## Development Setup

### Prerequisites

- Python 3.8 or higher
- [Poetry](https://python-poetry.org/) for dependency management
- Git

### Setting Up Your Development Environment

1. **Fork and clone the repository**

   ```bash
   git clone https://github.com/YOUR_USERNAME/lasier.git
   cd lasier
   ```

2. **Install dependencies**

   ```bash
   make install
   # or
   poetry install
   ```

   This will install all development dependencies including:
   - pytest (testing)
   - black (code formatting)
   - flake8 (linting)
   - isort (import sorting)
   - mypy (type checking)
   - pytest-cov (coverage)

3. **Install optional dependencies** (for testing specific adapters)

   ```bash
   # For Redis adapter testing
   poetry add --dev redis fakeredis
   
   # For Django adapter testing
   poetry add --dev django
   
   # For aiocache adapter testing
   poetry add --dev aiocache
   ```

4. **Verify your setup**

   ```bash
   make test
   ```

## Development Workflow

### Available Make Commands

```bash
make help           # Show all available commands
make clean          # Clean cache and temporary files
make check          # Run static code checks (flake8, isort, mypy, black)
make test           # Run unit tests
make coverage       # Run tests with coverage report
make install        # Install development dependencies
make outdate        # Show outdated dependencies
```

### Typical Development Cycle

1. **Create a feature branch**

   ```bash
   git checkout -b feature/your-feature-name
   # or
   git checkout -b fix/your-bug-fix
   ```

2. **Make your changes**

   Edit the code, add tests, update documentation

3. **Run tests frequently**

   ```bash
   make test
   ```

4. **Check code quality**

   ```bash
   make check
   ```

5. **Fix any issues**

   ```bash
   # Auto-format code
   poetry run black lasier tests
   poetry run isort lasier tests
   
   # Fix linting issues manually based on flake8 output
   poetry run flake8 .
   
   # Fix type issues based on mypy output
   poetry run mypy lasier
   ```

6. **Commit your changes**

   ```bash
   git add .
   git commit -m "feat: add new feature"
   ```

7. **Push and create a pull request**

   ```bash
   git push origin feature/your-feature-name
   ```

## Coding Standards

### Python Style Guide

We follow [PEP 8](https://www.python.org/dev/peps/pep-0008/) with some modifications enforced by our tools:

- **Line length**: 79 characters (enforced by black)
- **String quotes**: Single quotes preferred (black's `skip-string-normalization`)
- **Import sorting**: Managed by isort with black profile

### Code Formatting

We use **Black** for code formatting:

```bash
poetry run black lasier tests
```

Configuration in `pyproject.toml`:
```toml
[tool.black]
skip-string-normalization = true
line-length = 79
```

### Import Sorting

We use **isort** for organizing imports:

```bash
poetry run isort lasier tests
```

Configuration in `pyproject.toml`:
```toml
[tool.isort]
profile = "black"
line_length = 79
known_first_party = "lasier,tests"
atomic = true
```

### Type Hints

- **All functions and methods** should have type hints
- Use `Optional` for nullable values
- Use `Union` for multiple types
- Import from `typing` module

Example:
```python
from typing import Optional, Union

def example_function(
    key: str, 
    value: int, 
    timeout: Optional[Union[int, float]] = None
) -> bool:
    """Do something with the parameters."""
    return True
```

### Docstrings

We follow **Google style** docstrings:

```python
def function_name(param1: int, param2: str) -> bool:
    """Brief description of the function.
    
    More detailed description if needed. Can span multiple lines
    and include examples.
    
    Args:
        param1: Description of param1
        param2: Description of param2
        
    Returns:
        Description of return value
        
    Raises:
        ValueError: When param1 is negative
        
    Example:
        >>> function_name(42, "test")
        True
    """
    pass
```

### Logging

- Use the standard `logging` module
- Use appropriate log levels:
  - `DEBUG`: Detailed information for debugging
  - `INFO`: General information (e.g., failure count increases)
  - `WARNING`: Warning messages
  - `ERROR`: Error messages
  - `CRITICAL`: Critical issues (e.g., circuit opened)

Example:
```python
import logging

logger = logging.getLogger(__name__)

logger.info(f'Increase failure for: {key}')
logger.critical(f'Open circuit for {key}')
```

## Testing Guidelines

### Writing Tests

- Place tests in the `tests/` directory
- Mirror the source code structure
- Use descriptive test names: `test_should_open_circuit_when_max_failures_exceeded`
- Use pytest fixtures for common setup
- Test both success and failure cases

### Test Structure

```python
import pytest
from lasier.circuit_breaker.sync import CircuitBreaker

class TestCircuitBreaker:
    
    @pytest.fixture
    def cache(self):
        """Fixture for cache instance."""
        # Setup code
        return cache_instance
    
    @pytest.fixture
    def rule(self):
        """Fixture for rule instance."""
        return rule_instance
    
    def test_should_open_circuit_after_max_failures(self, cache, rule):
        """Test that circuit opens after reaching max failures."""
        # Arrange
        breaker = CircuitBreaker(rule=rule, cache=cache, ...)
        
        # Act
        for _ in range(5):
            with pytest.raises(ValueError):
                with breaker:
                    raise ValueError()
        
        # Assert
        assert breaker.is_circuit_open()
```

### Running Tests

```bash
# Run all tests
make test

# Run specific test file
poetry run pytest tests/circuit_breaker/test_sync.py

# Run specific test
poetry run pytest tests/circuit_breaker/test_sync.py::TestCircuitBreaker::test_should_open_circuit

# Run with coverage
make coverage

# Run with verbose output
poetry run pytest -v tests/
```

### Test Coverage

- Aim for **>90% code coverage**
- All new features must include tests
- Bug fixes should include regression tests

Check coverage:
```bash
make coverage
```

## Commit Messages

We follow the [Conventional Commits](https://www.conventionalcommits.org/) specification:

### Format

```
<type>(<scope>): <subject>

<body>

<footer>
```

### Types

- **feat**: A new feature
- **fix**: A bug fix
- **docs**: Documentation only changes
- **style**: Code style changes (formatting, missing semicolons, etc.)
- **refactor**: Code change that neither fixes a bug nor adds a feature
- **perf**: Performance improvements
- **test**: Adding or updating tests
- **chore**: Changes to build process or auxiliary tools

### Examples

```
feat(rules): add exponential backoff rule

Add a new rule that implements exponential backoff for circuit breaker
recovery. This allows for gradual service recovery after failures.

Closes #123
```

```
fix(adapters): handle redis connection errors gracefully

Previously, Redis connection errors would crash the application.
Now they are caught and logged appropriately.

Fixes #456
```

```
docs: add examples for Django integration

Add comprehensive examples showing how to integrate Lasier with
Django views and middleware.
```

## Pull Request Process

1. **Update documentation**
   - Update README.md if needed
   - Add docstrings to new code
   - Update CHANGELOG.md

2. **Ensure tests pass**
   ```bash
   make test
   make check
   make coverage
   ```

3. **Create the pull request**
   - Use a clear, descriptive title
   - Reference related issues
   - Describe your changes in detail
   - Include examples if applicable

4. **Code review**
   - Address reviewer feedback
   - Keep the PR focused on a single concern
   - Squash commits if requested

5. **Merge**
   - PRs are merged by maintainers
   - Ensure CI passes before merge

### Pull Request Template

```markdown
## Description
Brief description of changes

## Type of Change
- [ ] Bug fix
- [ ] New feature
- [ ] Breaking change
- [ ] Documentation update

## Checklist
- [ ] Tests added/updated
- [ ] Documentation updated
- [ ] Code follows style guidelines
- [ ] All tests pass
- [ ] Coverage maintained/improved

## Related Issues
Fixes #123
```

## Release Process

Releases are managed by project maintainers.

### Version Bumping

We use [bumpversion](https://github.com/peritus/bumpversion) for version management:

```bash
# Patch release (0.3.0 -> 0.3.1)
make release-patch

# Minor release (0.3.0 -> 0.4.0)
make release-minor

# Major release (0.3.0 -> 1.0.0)
make release-major
```

### Release Checklist

1. Update CHANGELOG.md
2. Bump version: `make release-<patch|minor|major>`
3. Create and push tag
4. Create GitHub release
5. Publish to PyPI (automated via CI)

## Questions?

Feel free to open an issue with the `question` label if you have any questions about contributing!

## Thank You!

Your contributions to open source, large or small, make projects like this possible. Thank you for taking the time to contribute.
