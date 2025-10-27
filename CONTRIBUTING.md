# Contributing to python-canerospace

We welcome contributions to the `python-canerospace` project! Whether you're fixing a bug, adding a new feature, improving documentation, or suggesting enhancements, your help is greatly appreciated.

This document outlines the guidelines for contributing to ensure a smooth and collaborative development process.

## Table of Contents

1.  [Getting Started](#getting-started)
    *   [Setting Up Your Development Environment](#setting-up-your-development-environment)
    *   [Project Structure Overview](#project-structure-overview)
2.  [Code Style & Linting](#code-style--linting)
    *   [Ruff (Linter)](#ruff-linter)
    *   [MyPy (Type Checker)](#mypy-type-checker)
    *   [IDE Integration](#ide-integration)
3.  [Type Hinting](#type-hinting)
    *   [Using `type | None` (Python 3.10+)](#using-type--none-python-310)
    *   [Benefits of Type Hinting](#benefits-of-type-hinting)
4.  [Testing](#testing)
    *   [Why Testing is Crucial](#why-testing-is-crucial)
    *   [Running Tests with Pytest](#running-tests-with-pytest)
    *   [Checking Test Coverage](#checking-test-coverage)
    *   [Writing New Tests](#writing-new-tests)
5.  [Commit Messages](#commit-messages)
    *   [Conventional Commits](#conventional-commits)
    *   [Structure of a Good Commit Message](#structure-of-a-good-commit-message)
6.  [Architectural Overview](#architectural-overview)
7.  [Contribution Workflow](#contribution-workflow)
    *   [Fork the Repository](#fork-the-repository)
    *   [Create a New Branch](#create-a-new-branch)
    *   [Make Your Changes](#make-your-changes)
    *   [Run Checks (Linting, Typing, Tests)](#run-checks-linting-typing-tests)
    *   [Commit and Push Your Changes](#commit-and-push-your-changes)
    *   [Open a Pull Request](#open-a-pull-request)
8.  [Pull Request Guidelines](#pull-request-guidelines)
    *   [What to Include in Your PR Description](#what-to-include-in-your-pr-description)
    *   [Addressing Feedback](#addressing-feedback)
9.  [Communication](#communication)

---

## 1. Getting Started

### Setting Up Your Development Environment

1.  **Fork the Repository**: Start by forking the `python-canerospace` repository to your GitHub account.
2.  **Clone Your Fork**:
    ```bash
    git clone https://github.com/SirFixAL0t/python-canerospace.git
    cd python-canerospace
    ```
3.  **Create a Virtual Environment**: It's highly recommended to use a virtual environment to manage dependencies.
    ```bash
    python -m venv .venv
    source .venv/bin/activate  # On Windows: .venv\Scripts\activate
    ```
4.  **Install Development Dependencies**:
    ```bash
    pip install -e ".[dev]"
    ```
    This command installs the project in editable mode (`-e`) and includes all development dependencies specified in `pyproject.toml` (like `pytest`, `ruff`, `mypy`).

### Project Structure Overview

Familiarize yourself with the project's directory structure:

*   `src/canaerospace/`: Contains the core library code.
    *   `core.py`: Core functionalities.
    *   `ecu.py`: Electronic Control Unit implementation.
    *   `frame.py`: CANAS message framing and parsing.
    *   `services.py`: Implementation of CANAS services.
    *   `driver.py`: CAN bus driver integration.
    *   `datatypes.py`: Data type definitions.
    *   `enums.py`: Enumerations for CANAS identifiers.
    *   `directory.py`: Identifier directory management.
    *   `identifier_distribution/`: Modules related to identifier distribution (e.g., `flight_state.py`).
    *   `generic_redundancy_resolver.py`: Logic for redundancy resolution.
    *   `units.py`: Unit conversions.
*   `tests/`: Unit and integration tests for the library.
*   `docs/`: (Future) Documentation files.
*   `pyproject.toml`: Project metadata, dependencies, and tool configurations (ruff, mypy, pytest).
*   `README.md`: Project overview.
*   `CONTRIBUTING.md`: This document.
*   `LICENSE`: Project license.
*   `architecture.md`: Detailed architectural overview.

## 2. Code Style & Linting

We use `ruff` for linting and `mypy` for static type checking to maintain consistent code quality and catch potential issues early.

### Ruff (Linter)

`ruff` is configured via `pyproject.toml` to enforce a consistent code style and identify common programming errors.

*   **How to run manually**:
    ```bash
    ruff check src tests
    ```
    To automatically fix some issues:
    ```bash
    ruff check src tests --fix
    ```
*   **Key Rules**: `ruff` combines many linters (like Flake8, Pylint, isort, Black). Pay attention to its suggestions, especially regarding formatting, unused imports, and variable naming.
*   **Deprecation Warning**: If you see warnings about top-level linter settings, ensure your `pyproject.toml` has `select` and other linter options nested under `[tool.ruff.lint]`. This project is already configured this way.

### MyPy (Type Checker)

`mypy` performs static analysis to ensure type correctness, helping to prevent runtime errors and improve code readability.

*   **How to run manually**:
    ```bash
    mypy src tests
    ```
*   **Strictness**: We aim for a high level of type correctness. Please address all `mypy` errors and warnings.

### IDE Integration

Most modern IDEs (like PyCharm, VS Code) have excellent integration with `ruff` and `mypy`. It's highly recommended to configure your IDE to run these tools automatically as you code. This provides instant feedback and helps you catch issues before committing.

## 3. Type Hinting

We leverage Python's type hints extensively to make the codebase more robust, readable, and maintainable.

### Using `type | None` (Python 3.10+)

For Python 3.10 and later, the preferred syntax for optional types is `type | None` (PEP 604) instead of `typing.Optional[type]`.

*   **Preferred**:
    ```python
    def get_value(data: dict) -> str | None:
        return data.get("key")
    ```
*   **Avoid (for Python 3.10+)**:
    ```python
    from typing import Optional

    def get_value(data: dict) -> Optional[str]:
        return data.get("key")
    ```
`ruff` is configured to automatically suggest this change if you use the older `Optional` syntax.

### Benefits of Type Hinting

*   **Improved Readability**: Clearly communicates the expected types of function arguments and return values.
*   **Early Error Detection**: `mypy` can catch type-related bugs before runtime.
*   **Better IDE Support**: Enables more accurate autocompletion, refactoring, and error checking in your IDE.
*   **Easier Refactoring**: Helps understand the impact of changes across the codebase.

## 4. Testing

Comprehensive testing is vital for ensuring the reliability and correctness of `python-canerospace`.

### Why Testing is Crucial

*   **Prevents Regressions**: Ensures that new changes don't break existing functionality.
*   **Validates Behavior**: Confirms that the code behaves as expected under various conditions.
*   **Documents Code**: Tests serve as executable examples of how the code is intended to be used.

### Running Tests with Pytest

We use `pytest` for our test suite.

*   **Run all tests**:
    ```bash
    pytest
    ```
*   **Run specific tests**:
    ```bash
    pytest tests/path/to/your_test_file.py
    pytest tests/path/to/your_test_file.py::test_function_name
    ```

### Checking Test Coverage

It's important to ensure that new code is adequately covered by tests.

*   **Run tests with coverage report**:
    ```bash
    pytest --cov=src --cov-report=term-missing
    ```
    This will show a summary of coverage and highlight lines that are not covered.

### Writing New Tests

*   **Location**: New tests should be placed in the `tests/` directory, mirroring the structure of the `src/` directory where possible.
*   **Naming**: Test files should start with `test_` (e.g., `test_frame.py`), and test functions should start with `test_` (e.g., `test_encode_message`).
*   **Scope**: Aim for a good balance of unit tests (testing individual functions/classes in isolation) and integration tests (testing how different components interact).
*   **Fixtures**: Utilize `pytest` fixtures (defined in `tests/conftest.py`) to set up common test environments or data.

## 5. Commit Messages

We follow the [Conventional Commits](https://www.conventionalcommits.org/en/v1.0.0/) specification for commit messages. This helps in generating changelogs, understanding the history, and automating releases.

### Conventional Commits

A commit message should be structured as follows:

```
<type>(<scope>): <description>

[optional body]

[optional footer(s)]
```

*   **`type`**: Must be one of the following:
    *   `feat`: A new feature
    *   `fix`: A bug fix
    *   `docs`: Documentation only changes
    *   `style`: Changes that do not affect the meaning of the code (white-space, formatting, missing semicolons, etc.)
    *   `refactor`: A code change that neither fixes a bug nor adds a feature
    *   `perf`: A code change that improves performance
    *   `test`: Adding missing tests or correcting existing tests
    *   `build`: Changes that affect the build system or external dependencies (e.g., pip, npm)
    *   `ci`: Changes to our CI configuration files and scripts
    *   `chore`: Other changes that don't modify src or test files
    *   `revert`: Reverts a previous commit
*   **`scope` (optional)**: The part of the codebase affected (e.g., `frame`, `ecu`, `driver`, `docs`).
*   **`description`**: A concise, imperative, present-tense summary of the change (max 72 characters).
*   **`body` (optional)**: A longer explanation of the commit, providing more context.
*   **`footer` (optional)**: Used for referencing issues (e.g., `Fixes #123`, `Closes #456`) or breaking changes (`BREAKING CHANGE:`).

### Structure of a Good Commit Message

```
feat(frame): Add support for new CANAS message type

This commit introduces a new CANAS message type for telemetry data.
It includes updates to the `CANASMessage` dataclass and the `build`
and `parse` functions in `frame.py` to handle the new structure.

The new message type allows for more efficient transmission of
flight state parameters.

Closes #789
```

## 6. Architectural Overview

Before making significant changes, it's highly recommended to review the project's architecture. The `architecture.md` file provides a detailed breakdown of the main components, their relationships, and how they map to the `mjs513/CANaerospace` C++ implementation. Understanding this will help you make informed decisions and ensure your contributions align with the project's design principles.

## 7. Contribution Workflow

### Fork the Repository

If you haven't already, fork the `python-canerospace` repository on GitHub.

### Create a New Branch

Always create a new branch for your changes. This keeps your work organized and makes it easier to manage pull requests.

```bash
git checkout main
git pull upstream main # Ensure your main branch is up-to-date
git checkout -b feature/my-awesome-feature # Or bugfix/issue-description
```

### Make Your Changes

Implement your feature, bug fix, or documentation improvement. Remember to:

*   Adhere to the [Code Style & Linting](#2-code-style--linting) guidelines.
*   Use [Type Hinting](#3-type-hinting) consistently.
*   Write or update [Tests](#4-testing) for your changes.

### Run Checks (Linting, Typing, Tests)

Before committing, always run the linting, type checking, and test suites to ensure your changes haven't introduced any new issues.

```bash
ruff check src tests --fix # Fix auto-fixable linting issues
ruff check src tests       # Check remaining linting issues
mypy src tests             # Check for type errors
pytest --cov=src           # Run tests and check coverage
```

Address any errors or warnings reported by these tools.

### Commit and Push Your Changes

Commit your changes using a [Conventional Commit](#5-commit-messages) message.

```bash
git add .
git commit -m "feat(module): Add new functionality"
git push origin feature/my-awesome-feature
```

### Open a Pull Request

Once your changes are pushed to your fork, go to the original `python-canerospace` repository on GitHub and open a new Pull Request (PR).

## 8. Pull Request Guidelines

### What to Include in Your PR Description

A good PR description helps reviewers understand your changes quickly.

*   **Clear Title**: A concise summary of the PR's purpose.
*   **Description**: Explain *what* your PR does and *why*.
    *   What problem does it solve?
    *   What new functionality does it add?
    *   How was it tested?
*   **References**: Link to any relevant issues (e.g., `Closes #123`, `Fixes #456`).
*   **Screenshots/Examples**: If applicable, include screenshots or code examples demonstrating the changes.

### Addressing Feedback

*   Be responsive to reviewer comments and questions.
*   If you make changes based on feedback, push new commits to your branch. GitHub will automatically update the PR.
*   If you disagree with a suggestion, explain your reasoning politely.

## 9. Communication

If you have questions, need clarification, or want to discuss a potential feature before working on it, please:

*   Open a GitHub Issue to start a discussion.
*   Reach out to the maintainers directly if appropriate.

Thank you for contributing to `python-canerospace`!
