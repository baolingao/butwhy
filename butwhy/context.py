"""
Source code and variable context extraction.

When an exception occurs, why gathers surrounding context to give
the LLM (or pattern matcher) enough information to explain *why*
the error happened, not just *what* the error is.

Extracted context includes:
  - The source file and line number
  - A few lines of surrounding source code
  - Local variables at the point of failure (truncated)
  - The full traceback summary
"""

from __future__ import annotations

import inspect
import linecache
import os
import reprlib
from types import FrameType
from typing import Any, Optional


def extract_frame_info(
    exc: BaseException,
    context_lines: int = 5,
    max_var_len: int = 200,
    show_source: bool = True,
    show_vars: bool = True,
) -> dict:
    """Extract rich context from an exception's traceback.

    Returns a dict with keys:
        file, lineno, func, source_line, source_context,
        local_vars, traceback_text
    """
    info: dict[str, Any] = {
        "file": "<unknown>",
        "lineno": 0,
        "func": "<module>",
        "source_line": "",
        "source_context": [],
        "local_vars": {},
        "traceback_text": "",
    }

    tb = exc.__traceback__
    if tb is None:
        return info

    # Walk to the innermost frame
    innermost = tb
    while innermost.tb_next is not None:
        innermost = innermost.tb_next

    frame = innermost.tb_frame
    lineno = innermost.tb_lineno
    filename = frame.f_code.co_filename
    funcname = frame.f_code.co_name

    info["file"] = filename
    info["lineno"] = lineno
    info["func"] = funcname

    # ── Source code context ──
    if show_source and filename and os.path.exists(filename):
        lines = linecache.getlines(filename)
        if lines:
            start = max(0, lineno - context_lines - 1)
            end = min(len(lines), lineno + context_lines)
            ctx = []
            for i in range(start, end):
                marker = ">>>" if (i + 1) == lineno else "   "
                ctx.append(f"  {marker} {i + 1:4d} | {lines[i].rstrip()}")
            info["source_context"] = ctx
            if 0 < lineno <= len(lines):
                info["source_line"] = lines[lineno - 1].strip()

    # ── Local variables ──
    if show_vars:
        repr_obj = reprlib.Repr()
        repr_obj.maxstring = max_var_len
        repr_obj.maxother = max_var_len
        repr_obj.maxdict = 10
        repr_obj.maxlist = 10
        repr_obj.maxtuple = 10

        for key, val in frame.f_locals.items():
            if key.startswith("__"):
                continue
            try:
                val_repr = repr_obj.repr(val)
            except Exception:
                val_repr = f"<repr failed: {type(val).__name__}>"
            info["local_vars"][key] = {
                "value": val_repr,
                "type": type(val).__name__,
            }

    # ── Full traceback text ──
    import traceback as tb_mod

    info["traceback_text"] = "".join(
        tb_mod.format_exception(type(exc), exc, tb)
    )

    return info


def format_context_for_llm(frame_info: dict) -> str:
    """Format the frame info into a compact string for LLM consumption."""
    parts = []

    parts.append(f"File: {frame_info['file']}")
    parts.append(f"Line: {frame_info['lineno']}")
    parts.append(f"Function: {frame_info['func']}")

    if frame_info["source_line"]:
        parts.append(f"Failing line: {frame_info['source_line']}")

    if frame_info["source_context"]:
        parts.append("\nSource context:")
        parts.extend(frame_info["source_context"])

    if frame_info["local_vars"]:
        parts.append("\nLocal variables:")
        for k, v in frame_info["local_vars"].items():
            parts.append(f"  {k}: {v['value']}  (type: {v['type']})")

    return "\n".join(parts)
