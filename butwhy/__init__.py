"""
why — Stop guessing. Start understanding.

    import butwhy

That's it. Your Python errors now explain themselves.

Three ways to use:

    1. Global (recommended):
        import butwhy
        1 / 0  # boom — why explains it

    2. Context manager:
        with butwhy.trace():
            1 / 0

    3. Decorator:
        @butwhy.explain
        def divide(a, b):
            return a / b

Set OPENAI_API_KEY or ANTHROPIC_API_KEY for AI-powered explanations.
No key? why falls back to built-in pattern matching. Still useful.

    >>> import butwhy
    >>> butwhy.this
"""

from __future__ import annotations

import os
import sys

__version__ = "0.1.0"
__author__ = "why contributors"
__license__ = "MIT"

# ── Re-export public API ──────────────────────────────────────────

from .config import get_config, set_config, WhyConfig
from .explainer import explain_error
from .hook import install, uninstall, is_active, trace, explain
from .cache import clear_cache

# ── Auto-install ──────────────────────────────────────────────────

if os.environ.get("BUTWHY_AUTOSTART", "1") != "0":
    install()


# ── butwhy.this — The Zen of Why ────────────────────────────────────

_ZEN_OF_WHY = """\
The Zen of Why, by why

Errors are not failures, they are teachers.
The traceback tells you what; why tells you why.
A good message answers the question before you ask it.
Read the variables, not just the line numbers.
If the error is obvious, the fix should be too.
Names matter: 'NoneType has no attribute' should mean something.
Context is king: a line number without variables is half a story.
The best debug is the one you didn't have to Google.
Simple errors deserve simple words.
Automate the explanation, not the understanding.
Now is better than never.
Although never is often better than *right* now.
If the implementation is hard to explain, it's a bad implementation.
If the implementation is easy to explain, it may be good.
Errors should never pass silently.
Unless explicitly silenced.
In the face of ambiguity, refuse the temptation to guess.
There should be one-- and preferably only one --obvious way to fix it.
Although that way may not be obvious at first unless you're why.
If why is not enough, read the source, Luke."""


class _This:
    """Printing this shows the Zen of Why. Like `import this`."""

    def __repr__(self) -> str:
        return _ZEN_OF_WHY

    def __str__(self) -> str:
        return _ZEN_OF_WHY

    def _print(self):
        print(_ZEN_OF_WHY)


this = _This()


# ── butwhy.fix() — Interactive auto-fix ─────────────────────────────

def fix(filepath: str | None = None, *, auto: bool = False) -> bool:
    """Attempt to auto-fix the most recent error's source file.

    After an error occurs, call butwhy.fix() to:
      1. Get an AI-generated code patch for the failing line
      2. Preview the diff
      3. Apply the fix (with confirmation unless auto=True)

    Args:
        filepath: Path to the file to fix. If None, uses the last
                  error's file.
        auto: If True, skip confirmation prompt.

    Returns True if a fix was applied, False otherwise.

    Note: Requires an AI provider (set OPENAI_API_KEY or similar).
          Pattern-matching mode cannot generate code patches.
    """
    from .explainer import _get_provider
    from .config import get_config

    cfg = get_config()
    provider = _get_provider()

    if not provider or not provider.is_available():
        print(
            "butwhy.fix() requires an AI provider.\n"
            "Set OPENAI_API_KEY or ANTHROPIC_API_KEY to use this feature.",
            file=sys.stderr,
        )
        return False

    # We need the last error context — stored by the excepthook
    last_error = getattr(sys, "_butwhy_last_error", None)
    if last_error is None:
        print(
            "No recent error to fix. Run some code that crashes first.",
            file=sys.stderr,
        )
        return False

    exc = last_error["exc"]
    frame_info = last_error["frame_info"]

    target_file = filepath or frame_info.get("file", "")
    lineno = frame_info.get("lineno", 0)
    source_line = frame_info.get("source_line", "")

    if not target_file or not os.path.exists(target_file):
        print(f"Cannot find file to fix: {target_file}", file=sys.stderr)
        return False

    # Read the file
    with open(target_file, "r", encoding="utf-8") as f:
        file_lines = f.readlines()

    # Build fix prompt
    context_str = "\n".join(frame_info.get("source_context", []))

    if cfg.language == "zh":
        prompt = f"""请修复以下 Python 代码中的错误。

文件: {target_file}
错误行 ({lineno}): {source_line}
错误: {type(exc).__name__}: {exc}

代码上下文:
{context_str}

请只返回修复后的那一行代码（不要返回整个文件，不要加markdown标记）。
如果需要多行修复，返回替换代码块，用 --- 分隔旧行和新行。"""
    else:
        prompt = f"""Fix the error in this Python code.

File: {target_file}
Failing line ({lineno}): {source_line}
Error: {type(exc).__name__}: {exc}

Code context:
{context_str}

Return ONLY the fixed line(s) of code. No markdown fences, no explanation.
If multiple lines need changing, return them as a code block."""

    try:
        fix_code = provider.explain(prompt, timeout=cfg.timeout)
    except Exception as e:
        print(f"Failed to generate fix: {e}", file=sys.stderr)
        return False

    # Clean up the response
    fix_code = fix_code.strip()
    if fix_code.startswith("```"):
        lines = fix_code.split("\n")
        lines = [l for l in lines if not l.strip().startswith("```")]
        fix_code = "\n".join(lines).strip()

    # Show diff
    print(f"\n  Suggested fix for {target_file}:{lineno}\n", file=sys.stderr)
    print(f"  {'-' * 50}", file=sys.stderr)
    print(f"  - {source_line}", file=sys.stderr)
    print(f"  + {fix_code}", file=sys.stderr)
    print(f"  {'-' * 50}\n", file=sys.stderr)

    # Confirm
    if not auto:
        try:
            response = input("  Apply this fix? [y/N] ").strip().lower()
            if response not in ("y", "yes"):
                print("  Fix not applied.", file=sys.stderr)
                return False
        except (EOFError, KeyboardInterrupt):
            print("\n  Fix not applied.", file=sys.stderr)
            return False

    # Apply fix — replace the line
    if 0 < lineno <= len(file_lines):
        new_lines = fix_code.split("\n")
        file_lines[lineno - 1: lineno] = [l + "\n" for l in new_lines]

        with open(target_file, "w", encoding="utf-8") as f:
            f.writelines(file_lines)

        print(f"  Applied fix to {target_file}:{lineno}", file=sys.stderr)
        return True

    return False


# ── butwhy.report() — Error statistics ──────────────────────────────

_error_stats: list[dict] = []


def _record_error(exc: BaseException, frame_info: dict):
    """Record an error for statistics (called by the hook)."""
    _error_stats.append({
        "type": type(exc).__name__,
        "message": str(exc),
        "file": frame_info.get("file", ""),
        "func": frame_info.get("func", ""),
    })


def report(top: int = 5) -> str:
    """Show a summary of errors encountered in this session.

    Args:
        top: Number of most common error types to show.

    Returns a formatted string showing error frequency.
    """
    if not _error_stats:
        return "No errors recorded in this session."

    from collections import Counter

    type_counts = Counter(e["type"] for e in _error_stats)
    msg_counts = Counter(
        f"{e['type']}: {e['message'][:60]}" for e in _error_stats
    )

    lines = [f"\n  butwhy.report() — {len(_error_stats)} error(s) this session\n"]

    lines.append(f"  Top {top} error types:")
    for etype, count in type_counts.most_common(top):
        bar = "#" * count
        lines.append(f"    {etype:25s} {count:3d} {bar}")

    lines.append(f"\n  Top {top} recurring errors:")
    for msg, count in msg_counts.most_common(top):
        lines.append(f"    [{count}x] {msg}")

    lines.append("")

    return "\n".join(lines)


# ── Jupyter / IPython magic ───────────────────────────────────────

def _load_ipython_extension(ipython):
    """Register %why magic for Jupyter/IPython.

    Usage in a notebook:
        %load_ext why
        # or
        import butwhy  # auto-registers

    Then all cell errors are explained automatically.
    """
    from IPython.core.magic import Magics, magics_class, line_magic

    @magics_class
    class WhyMagics(Magics):
        @line_magic
        def why(self, line):
            """Toggle why error explanations in this notebook."""
            if line.strip() == "off":
                uninstall()
                print("why: explanations disabled")
            elif line.strip() == "report":
                print(report())
            else:
                install()
                print("why: explanations enabled — errors will be explained")

    ipython.register_magics(WhyMagics)

    # Also install the global hook
    install()


# Auto-register with IPython if available
try:
    from IPython import get_ipython
    ip = get_ipython()
    if ip is not None:
        _load_ipython_extension(ip)
except ImportError:
    pass


# ── __all__ ───────────────────────────────────────────────────────

__all__ = [
    "install",
    "uninstall",
    "is_active",
    "trace",
    "explain",
    "explain_error",
    "this",
    "fix",
    "report",
    "get_config",
    "set_config",
    "WhyConfig",
    "clear_cache",
    "cli",
    "__version__",
]
