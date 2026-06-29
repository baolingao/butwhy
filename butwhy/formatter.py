"""
ANSI terminal formatting — zero dependencies.

Produces colored, structured output for error explanations.
Gracefully degrades on non-TTY / Windows without color support.
"""

from __future__ import annotations

import os
import sys

# ── ANSI codes ────────────────────────────────────────────────────

_RESET = "\033[0m"
_BOLD = "\033[1m"
_DIM = "\033[2m"

_RED = "\033[91m"
_GREEN = "\033[92m"
_YELLOW = "\033[93m"
_BLUE = "\033[94m"
_MAGENTA = "\033[95m"
_CYAN = "\033[96m"

# Detect color support
def _supports_color() -> bool:
    if os.environ.get("NO_COLOR"):
        return False
    if os.environ.get("BUTWHY_NO_COLOR"):
        return False
    if sys.platform == "win32":
        # Windows 10+ supports ANSI; older versions may not
        try:
            import ctypes
            kernel32 = ctypes.windll.kernel32
            return kernel32.GetConsoleMode(kernel32.GetStdHandle(-11)) & 0x4 != 0
        except Exception:
            return False
    return hasattr(sys.stderr, "isatty") and sys.stderr.isatty()


_COLOR = _supports_color()


def _c(text: str, *codes: str) -> str:
    """Wrap text in ANSI codes if color is enabled."""
    if not _COLOR:
        return text
    return "".join(codes) + text + _RESET


# ── Formatters ────────────────────────────────────────────────────

def format_explanation(
    exc_type: str,
    exc_message: str,
    frame_info: dict,
    summary: str,
    cause: str,
    fix: str,
    source: str = "pattern",  # pattern | ai
    confidence: float = 0.0,
    language: str = "en",
) -> str:
    """Format a complete explanation block for terminal output."""
    lines = []
    width = 60

    # ── Header ──
    lines.append(_c("=" * width, _DIM))
    lines.append(
        _c(f"  {exc_type}: ", _BOLD, _RED) +
        _c(exc_message, _BOLD)
    )
    if frame_info.get("file") and frame_info.get("lineno"):
        loc = f"{frame_info['file']}:{frame_info['lineno']}"
        lines.append(_c(f"  at {loc}", _DIM))
    lines.append(_c("=" * width, _DIM))
    lines.append("")

    # ── Source badge ──
    if source == "ai":
        badge = _c("[AI explained]", _MAGENTA)
    else:
        badge = _c(f"[pattern match · {int(confidence * 100)}%]", _CYAN)
    lines.append(f"  {badge}")
    lines.append("")

    # ── Summary ──
    if summary:
        lines.append(_c("  Summary:", _BOLD, _YELLOW))
        for line in summary.split("\n"):
            lines.append(f"    {line}")
        lines.append("")

    # ── Cause ──
    if cause:
        lines.append(_c("  Cause:", _BOLD, _YELLOW))
        for line in cause.split("\n"):
            lines.append(f"    {line}")
        lines.append("")

    # ── Fix ──
    if fix:
        lines.append(_c("  Fix:", _BOLD, _GREEN))
        for line in fix.split("\n"):
            lines.append(f"    {line}")
        lines.append("")

    # ── Variables ──
    local_vars = frame_info.get("local_vars", {})
    if local_vars:
        lines.append(_c("  Variables at error:", _BOLD, _BLUE))
        for k, v in list(local_vars.items())[:8]:
            val = v["value"]
            if len(val) > 60:
                val = val[:57] + "..."
            type_str = v["type"]
            lines.append(f"    {k} = {val}  {_c('(' + type_str + ')', _DIM)}")
        if len(local_vars) > 8:
            lines.append(f"    {len(local_vars) - 8} more...")
        lines.append("")

    # ── Source context ──
    ctx = frame_info.get("source_context", [])
    if ctx:
        lines.append(_c("  Code context:", _BOLD, _BLUE))
        for line in ctx:
            if ">>>" in line:
                lines.append(_c(line, _BOLD, _RED))
            else:
                lines.append(_c(line, _DIM))
        lines.append("")

    lines.append(_c("=" * width, _DIM))

    return "\n".join(lines)


def format_traceback_fallback(exc: BaseException, frame_info: dict) -> str:
    """Enhanced traceback for Layer 3 (no pattern or AI available)."""
    lines = []
    width = 60

    lines.append(_c("=" * width, _DIM))
    exc_type = type(exc).__name__
    lines.append(
        _c(f"  {exc_type}: ", _BOLD, _RED) +
        _c(str(exc), _BOLD)
    )
    if frame_info.get("file"):
        loc = f"{frame_info['file']}:{frame_info.get('lineno', '?')}"
        lines.append(_c(f"  at {loc}", _DIM))
    lines.append(_c("=" * width, _DIM))
    lines.append("")

    # Variables
    local_vars = frame_info.get("local_vars", {})
    if local_vars:
        lines.append(_c("  Local variables:", _BOLD, _BLUE))
        for k, v in list(local_vars.items())[:8]:
            val = v["value"]
            if len(val) > 60:
                val = val[:57] + "..."
            type_str = v["type"]
            lines.append(f"    {k} = {val}  {_c('(' + type_str + ')', _DIM)}")
        lines.append("")

    # Source context
    ctx = frame_info.get("source_context", [])
    if ctx:
        lines.append(_c("  Code context:", _BOLD, _BLUE))
        for line in ctx:
            if ">>>" in line:
                lines.append(_c(line, _BOLD, _RED))
            else:
                lines.append(_c(line, _DIM))
        lines.append("")

    # Full traceback
    tb_text = frame_info.get("traceback_text", "")
    if tb_text:
        lines.append(_c("  Full traceback:", _DIM))
        lines.append(_c(tb_text.rstrip(), _DIM))
        lines.append("")

    lines.append(_c("=" * width, _DIM))

    return "\n".join(lines)
