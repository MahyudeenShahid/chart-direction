# Contributing to chart-direction

First off — thank you for taking the time to contribute! 🎉

All contributions are welcome: bug reports, feature requests, documentation
improvements, and pull requests.

---

## Table of Contents

- [Code of Conduct](#code-of-conduct)
- [Getting Started](#getting-started)
- [Development Setup](#development-setup)
- [Running Tests](#running-tests)
- [Submitting a Pull Request](#submitting-a-pull-request)
- [Reporting Bugs](#reporting-bugs)
- [Suggesting Features](#suggesting-features)
- [Style Guide](#style-guide)

---

## Code of Conduct

This project follows the [Contributor Covenant](https://www.contributor-covenant.org/)
Code of Conduct. Be respectful and constructive.

---

## Getting Started

1. [Fork the repository](https://github.com/MahyudeenShahid/chart-direction/fork)
2. Clone your fork:
   ```bash
   git clone https://github.com/<MahyudeenShahid>/chart-direction.git
   cd chart-direction
   ```
3. Create a feature branch:
   ```bash
   git checkout -b feat/my-awesome-feature
   ```

---

## Development Setup

```bash
# Create a virtual environment
python -m venv .venv
source .venv/bin/activate   # Windows: .venv\Scripts\activate

# Install in editable mode with dev dependencies
pip install -e ".[dev]"
```

---

## Running Tests

```bash
pytest tests/ -v --cov=chart_direction
```

Place test images in `tests/fixtures/` and write tests in `tests/test_detector.py`.

---

## Submitting a Pull Request

1. Make sure all tests pass.
2. Format your code:
   ```bash
   black chart_direction/
   ruff check chart_direction/
   ```
3. Add an entry to `CHANGELOG.md` under `[Unreleased]`.
4. Push your branch and open a PR against `main`.
5. Fill in the PR template — describe *what* changed and *why*.

---

## Reporting Bugs

Open an issue with the **Bug Report** template and include:

- Python version and OS
- `pip show chart-direction` output
- Minimal code that reproduces the issue
- The chart image if possible (or a synthetic one that shows the same problem)

---

## Suggesting Features

Open an issue with the **Feature Request** template.  Describe:
- What problem it solves
- Proposed API (optional)
- Any relevant papers or references

---

## Style Guide

| Tool  | Config               |
|-------|----------------------|
| Black | `line-length = 100`  |
| Ruff  | `select = E,F,W,I`   |
| Mypy  | strict off, imports ignored |

Follow existing naming conventions:
- Public methods: `snake_case`
- Private helpers: `_leading_underscore`
- Constants: `UPPER_CASE`
