# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [Unreleased]

### Changed
- PyPI package name changed from `why` to `butwhy` (the `why` name was
  taken by a 2017 abandoned textbook exercise). Import name remains `why`.
- CLI command changed from `why` to `butwhy`
- Updated README to reflect the `pip install butwhy` → `import why` flow

### Added
- CLI entry point (`butwhy` command)
- `python -m why` support
- `--explain FILE` flag to run scripts with explanations
- `--clear-cache` flag

## [0.1.0] - 2026-06-28

### Added
- Core `import why` global hook installation
- Three-layer fallback: AI explanation → pattern matching → enhanced traceback
- Built-in pattern matching for 12+ common error types:
  - NameError, TypeError, ValueError, IndexError, KeyError
  - AttributeError, ZeroDivisionError, ImportError/ModuleNotFoundError
  - FileNotFoundError, SyntaxError, RecursionError
  - UnicodeDecodeError, IndentationError/TabError
- Three LLM providers (zero-dependency, pure urllib):
  - OpenAI (and any OpenAI-compatible API)
  - Anthropic Claude
  - Ollama (local, offline)
- `why.trace()` context manager (with reraise option)
- `@why.explain` decorator
- `why.fix()` interactive auto-fix
- `why.this` — The Zen of Why
- `why.report()` — error statistics
- Jupyter/IPython `%why` magic command
- On-disk caching with 7-day TTL
- ANSI terminal formatting with NO_COLOR support
- Full environment variable configuration (no config file needed)
- Chinese language support (`WHY_LANGUAGE=zh`)
- 49 tests across patterns, core API, and providers
- CI matrix: 3 OS × 5 Python versions
- Zero external dependencies (pure Python stdlib)
