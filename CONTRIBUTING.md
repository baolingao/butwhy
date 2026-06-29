# Contributing to why

Thank you for your interest in contributing to why! This document covers everything you need to know.

## Quick start

```bash
git clone https://github.com/BaolinGao/butwhy.git
cd butwhy
pip install -e ".[dev]"
pytest
```

## Project structure

```
why/
├── why/                    # Main package
│   ├── __init__.py         # Public API, why.this, why.fix(), Jupyter magic
│   ├── __main__.py         # python -m why support
│   ├── cli.py              # `why` command line entry point
│   ├── config.py           # Configuration + provider auto-detection
│   ├── context.py          # Source code + variable context extraction
│   ├── patterns.py         # Built-in error pattern matching (12+ types)
│   ├── explainer.py        # Core engine: three-layer fallback orchestration
│   ├── formatter.py        # ANSI terminal formatting
│   ├── cache.py            # On-disk explanation caching
│   ├── hook.py             # sys.excepthook + context manager + decorator
│   └── providers/          # LLM providers (all zero-dependency, pure urllib)
│       ├── __init__.py     # BaseProvider ABC
│       ├── openai.py       # OpenAI-compatible API
│       ├── anthropic.py    # Anthropic Claude
│       └── ollama.py       # Local Ollama
├── tests/                  # Test suite (49 tests)
├── examples/               # Usage examples
└── .github/workflows/      # CI
```

## Core design principles

These are non-negotiable. If your contribution violates any of these, it will not be merged.

1. **Zero dependencies.** why uses only the Python standard library. Do not add any `import` of a third-party package. Use `urllib` for HTTP, `json` for parsing, `re` for regex. This is the #1 selling point.

2. **Never crash.** If the AI provider fails, fall back to patterns. If patterns fail, fall back to enhanced traceback. If formatting fails, print raw text. why must never make the user's situation worse.

3. **Lazy initialization.** `import why` must be instant. No network calls, no file I/O, no provider probing at import time. Everything happens on first error.

4. **Optional dependencies use try/except.** If you add IPython integration, Jupyter support, or anything that could be optional, wrap the import in `try/except ImportError`.

## How to add a new error pattern

This is the most common contribution. Add a handler in `patterns.py`:

```python
@_register(["YourErrorType"])
def _your_error(exc, frame_info):
    msg = str(exc)

    # Extract useful info from the message
    m = re.search(r"some pattern: '(.+)'", msg)
    detail = m.group(1) if m else "unknown"

    return PatternMatch(
        summary=f"Short description mentioning {detail}",
        cause=(
            f"2-3 sentences explaining WHY this happens.\n"
            f"Reference the actual variable values when relevant."
        ),
        fix=(
            "Specific, actionable fix with code example:\n"
            "  do_this_thing()"
        ),
        confidence=0.85,
    )
```

Then add a test in `tests/test_patterns.py`:

```python
def test_your_error():
    frame = _make_frame_info("your_code()", {"x": {"value": "1", "type": "int"}})
    result = match_pattern("YourErrorType", "some pattern: 'detail'", frame)
    assert result is not None
    assert "detail" in result.summary
    assert result.confidence >= 0.7
```

## How to add a new provider

1. Create `why/providers/yourprovider.py`
2. Inherit from `BaseProvider`, implement `explain()` and `is_available()`
3. Use `urllib.request` for HTTP (no third-party HTTP libraries)
4. Register it in `why/explainer.py` `_get_provider()`
5. Add config fields in `why/config.py`
6. Add tests in `tests/test_providers.py` (mock the HTTP calls)

## Testing

```bash
# Run all tests
pytest

# With coverage
pytest --cov=why --cov-report=term-missing

# Run specific test file
pytest tests/test_patterns.py -v
```

All tests must pass on Python 3.9 through 3.13. The CI matrix covers:
- Ubuntu / Windows / macOS
- Python 3.9, 3.10, 3.11, 3.12, 3.13

## Pull request checklist

- [ ] Tests pass (`pytest`)
- [ ] No new dependencies added (check `pyproject.toml`)
- [ ] `import why` is still instant (no I/O at import time)
- [ ] New code has docstrings
- [ ] If adding a pattern: test included
- [ ] If adding a provider: mocked tests included
- [ ] CHANGELOG.md updated

## Style

- Use `from __future__ import annotations` for forward references
- Type hints are encouraged but not enforced everywhere
- Docstrings: triple-quote, describe what the function does
- Keep functions focused — if it's over 50 lines, consider splitting

## Reporting bugs

When reporting a bug, please include:
1. Python version
2. OS
3. The exact error message and traceback
4. Whether you have an API key set (don't share the key)
5. Minimal reproduction code

## License

By contributing, you agree that your contributions will be licensed under the MIT license.
