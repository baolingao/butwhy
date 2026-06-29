"""
Built-in error pattern matching — the zero-dependency fallback.

When no LLM provider is available (or the user doesn't have an API key),
why still provides useful explanations via heuristic pattern matching
on the exception type, message, and source context.

This module is intentionally dependency-free and fast.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Optional


@dataclass
class PatternMatch:
    """Result of matching an error against a known pattern."""

    summary: str
    cause: str
    fix: str
    confidence: float  # 0.0 - 1.0


# ── Pattern registry ──────────────────────────────────────────────

_PATTERNS: list[dict] = []


def _register(exc_types: list[str]):
    """Decorator to register a pattern handler."""

    def deco(func):
        for et in exc_types:
            _PATTERNS.append({"exc_type": et, "handler": func})
        return func

    return deco


# ── NameError ─────────────────────────────────────────────────────

@_register(["NameError"])
def _name_error(exc, frame_info):
    msg = str(exc)
    m = re.match(r"name '(\w+)' is not defined", msg)
    name = m.group(1) if m else "the variable"

    return PatternMatch(
        summary=f"`{name}` is used but never defined",
        cause=(
            f"Python doesn't recognize `{name}`. This usually means:\n"
            f"  - It's a typo (check spelling)\n"
            f"  - You forgot to import it\n"
            f"  - It's defined in a different scope (e.g. inside a function)"
        ),
        fix=(
            f"Check the spelling of `{name}`. If it's from a module, "
            f"add the import at the top. If it's defined inside a function "
            f"or if/else block, declare it as `global {name}` or move it "
            f"to the outer scope."
        ),
        confidence=0.9,
    )


# ── TypeError ─────────────────────────────────────────────────────

@_register(["TypeError"])
def _type_error(exc, frame_info):
    msg = str(exc)

    # unsupported operand type(s)
    m = re.search(r"unsupported operand type\(s\) for (.+): '(\w+)' and '(\w+)'", msg)
    if m:
        op, t1, t2 = m.groups()
        return PatternMatch(
            summary=f"Can't use `{op}` between `{t1}` and `{t2}`",
            cause=(
                f"The `{op}` operator doesn't work between `{t1}` and `{t2}`.\n"
                f"For example, you can't add a string to an integer: `1 + 'a'`."
            ),
            fix=(
                f"Convert both values to the same type first. "
                f"For example: `str(x) + y` or `int(x) + y`."
            ),
            confidence=0.85,
        )

    # missing required positional argument
    m = re.search(r"missing (\d+) required positional argument", msg)
    if m:
        return PatternMatch(
            summary="Function called with too few arguments",
            cause=(
                "The function expects more arguments than you provided. "
                "Check the function definition for required parameters."
            ),
            fix="Add the missing argument(s) when calling the function, "
                "or give the parameter a default value in the definition.",
            confidence=0.8,
        )

    # object is not subscriptable
    if "not subscriptable" in msg:
        return PatternMatch(
            summary="Trying to use [] on something that doesn't support it",
            cause=(
                "You're using `obj[key]` on an object that doesn't support "
                "indexing (e.g. a number or None)."
            ),
            fix="Check the type of the variable. If it should be a list/dict, "
                "verify the assignment didn't fail or return None.",
            confidence=0.75,
        )

    return PatternMatch(
        summary=f"Type mismatch: {msg}",
        cause=f"An operation received a value of the wrong type: {msg}",
        fix="Check the types of the variables involved. Use `type(x)` to inspect.",
        confidence=0.5,
    )


# ── ValueError ────────────────────────────────────────────────────

@_register(["ValueError"])
def _value_error(exc, frame_info):
    msg = str(exc)

    if "invalid literal for int()" in msg:
        return PatternMatch(
            summary="Can't convert string to int — it contains non-digit characters",
            cause=(
                "`int('abc')` fails because 'abc' isn't a valid integer string.\n"
                "Common cause: reading from input/file and not stripping whitespace "
                "or the value is actually text, not a number."
            ),
            fix="Strip whitespace first: `int(s.strip())`. If the value may be "
                "non-numeric, use a try/except or validate with `s.isdigit()`.",
            confidence=0.9,
        )

    if "not enough values to unpack" in msg:
        return PatternMatch(
            summary="Unpacking failed — not enough items on the right side",
            cause=(
                "You're doing `a, b = something` but `something` has fewer "
                "than 2 items."
            ),
            fix="Check the length of the iterable, or use `a, *rest = something` "
                "to capture remaining items.",
            confidence=0.85,
        )

    if "too many values to unpack" in msg:
        return PatternMatch(
            summary="Unpacking failed — too many items on the right side",
            cause="You're doing `a, b = something` but `something` has more than 2 items.",
            fix="Add more variables on the left, or use `a, *rest = something`.",
            confidence=0.85,
        )

    return PatternMatch(
        summary=f"Invalid value: {msg}",
        cause=f"A value was correct in type but wrong in content: {msg}",
        fix="Inspect the actual value with print/debugger before the failing line.",
        confidence=0.5,
    )


# ── IndexError ────────────────────────────────────────────────────

@_register(["IndexError"])
def _index_error(exc, frame_info):
    msg = str(exc)
    return PatternMatch(
        summary="List index out of range",
        cause=(
            "You're accessing an index that doesn't exist in the list.\n"
            f"Detail: {msg}\n"
            "Remember: list indices start at 0, so a list of 3 items has "
            "indices 0, 1, 2 — not 3."
        ),
        fix=(
            "Check `len(your_list)` before indexing. "
            "Or iterate directly with `for item in list` instead of using indices."
        ),
        confidence=0.92,
    )


# ── KeyError ──────────────────────────────────────────────────────

@_register(["KeyError"])
def _key_error(exc, frame_info):
    msg = str(exc)
    # KeyError wraps the key in quotes if it's a string
    key = msg.strip("'\"")
    return PatternMatch(
        summary=f"Dictionary key `{key}` not found",
        cause=(
            f"You're accessing `dict['{key}']` but the key '{key}' doesn't "
            f"exist in the dictionary."
        ),
        fix=(
            "Use `dict.get('key', default)` to avoid the error, or check "
            "`if key in dict` first."
        ),
        confidence=0.95,
    )


# ── AttributeError ────────────────────────────────────────────────

@_register(["AttributeError"])
def _attr_error(exc, frame_info):
    msg = str(exc)

    # 'NoneType' object has no attribute 'X'
    m = re.search(r"'NoneType' object has no attribute '(\w+)'", msg)
    if m:
        attr = m.group(1)
        return PatternMatch(
            summary=f"Calling `.{attr}()` on None",
            cause=(
                f"The variable is `None` when you expected an object.\n"
                f"This usually means a function returned None (maybe it "
                f"forgot a `return` statement), or a lookup failed silently."
            ),
            fix=(
                "Add a None check: `if x is not None: x.{attr}()`. "
                "Or trace back to find why the variable is None — "
                "check the function that assigned it.".format(attr=attr)
            ),
            confidence=0.93,
        )

    # general: 'X' object has no attribute 'Y'
    m = re.search(r"'(\w+)' object has no attribute '(\w+)'", msg)
    if m:
        obj_type, attr = m.groups()
        return PatternMatch(
            summary=f"`{obj_type}` has no attribute `{attr}`",
            cause=(
                f"You're calling `.{attr}` on a `{obj_type}`, but `{obj_type}` "
                f"doesn't have that attribute/method.\n"
                f"Common causes: typo in the method name, wrong type, "
                f"or you need a different method (e.g. `.append` vs `.add`)."
            ),
            fix=(
                f"Check `dir(your_var)` to see available attributes. "
                f"Common mix-ups: lists use `.append()`, sets use `.add()`, "
                f"strings use `.strip()` not `.trim()`."
            ),
            confidence=0.85,
        )

    return PatternMatch(
        summary=f"Attribute error: {msg}",
        cause=msg,
        fix="Check the object type and its available attributes with `dir()`.",
        confidence=0.5,
    )


# ── ZeroDivisionError ─────────────────────────────────────────────

@_register(["ZeroDivisionError"])
def _zero_div(exc, frame_info):
    msg = str(exc)
    return PatternMatch(
        summary="Division by zero",
        cause=(
            f"You're dividing by zero: {msg}\n"
            "The denominator evaluated to 0."
        ),
        fix=(
            "Check the denominator before dividing:\n"
            "  if denominator != 0: result = a / denominator\n"
            "  else: result = 0  # or handle the case"
        ),
        confidence=0.98,
    )


# ── ImportError / ModuleNotFoundError ─────────────────────────────

@_register(["ImportError", "ModuleNotFoundError"])
def _import_error(exc, frame_info):
    msg = str(exc)
    m = re.search(r"No module named '([\w.]+)'", msg)
    mod = m.group(1) if m else "the module"

    # Heuristic: check if the installed name differs from the import name
    install_map = {
        "cv2": "pip install opencv-python",
        "PIL": "pip install Pillow",
        "yaml": "pip install pyyaml",
        "bs4": "pip install beautifulsoup4",
        "sklearn": "pip install scikit-learn",
        "tensorflow": "pip install tensorflow",
        "torch": "pip install torch",
        "dateutil": "pip install python-dateutil",
        "dotenv": "pip install python-dotenv",
        "jose": "pip install python-jose",
        "magic": "pip install python-magic",
        "docx": "pip install python-docx",
        "pptx": "pip install python-pptx",
        "serial": "pip install pyserial",
        "usb": "pip install pyusb",
        "fitz": "pip install pymupdf",
        "win32com": "pip install pywin32",
    }

    install_hint = install_map.get(
        mod.split(".")[0], f"pip install {mod.split('.')[0]}"
    )

    return PatternMatch(
        summary=f"Module `{mod}` not found",
        cause=(
            f"Python can't find the `{mod}` module.\n"
            f"Either it's not installed, or you're using the wrong name "
            f"in your import."
        ),
        fix=(
            f"Install it:  `{install_hint}`\n"
            f"If it's already installed, make sure you're activating the "
            f"correct virtual environment, and that the import name matches "
            f"the package name."
        ),
        confidence=0.9,
    )


# ── FileNotFoundError ─────────────────────────────────────────────

@_register(["FileNotFoundError"])
def _file_not_found(exc, frame_info):
    msg = str(exc)
    # extract path from [Errno 2] No such file or directory: '/path'
    m = re.search(r"No such file or directory: '(.+)'", msg)
    path = m.group(1) if m else "the file"

    return PatternMatch(
        summary=f"File not found: `{path}`",
        cause=(
            f"The path `{path}` doesn't exist.\n"
            f"Common causes: typo in the path, relative path resolved from "
            f"the wrong working directory, or the file was moved/deleted."
        ),
        fix=(
            "Check the path with `os.path.exists(path)`. "
            "If using a relative path, check `os.getcwd()` to see where "
            "Python is looking. Use `__file__` to build paths relative "
            "to your script."
        ),
        confidence=0.95,
    )


# ── SyntaxError ───────────────────────────────────────────────────

@_register(["SyntaxError"])
def _syntax_error(exc, frame_info):
    msg = str(exc)

    if "invalid syntax" in msg.lower() and frame_info:
        line = frame_info.get("source_line", "")
        # Check for common mistakes
        if line:
            if re.search(r"=\s*[^=]", line) and "==" not in line:
                # Could be = vs ==
                pass  # hard to tell without more context
            if "if" in line and ":" not in line:
                return PatternMatch(
                    summary="Missing colon `:` after if/for/while/def",
                    cause="Python requires a colon at the end of if, for, while, def, class statements.",
                    fix=f"Add a colon: `if condition:`",
                    confidence=0.7,
                )

    if "unexpected EOF" in msg.lower():
        return PatternMatch(
            summary="Unexpected end of file — missing closing bracket",
            cause="Python reached the end of the file while still expecting more code. Usually an unclosed `(`, `[`, `{`, or triple-quote.",
            fix="Check for unclosed parentheses, brackets, or string quotes.",
            confidence=0.8,
        )

    if "EOL while scanning string literal" in msg:
        return PatternMatch(
            summary="Unclosed string — missing closing quote",
            cause="A string literal wasn't closed. You opened a quote but didn't close it on the same line.",
            fix="Add the matching closing quote (\", ', or \"\"\").",
            confidence=0.85,
        )

    return PatternMatch(
        summary=f"Syntax error: {msg}",
        cause=f"Python can't parse this line: {msg}",
        fix="Check for missing colons, brackets, quotes, or indentation errors.",
        confidence=0.5,
    )


# ── RecursionError ────────────────────────────────────────────────

@_register(["RecursionError"])
def _recursion_error(exc, frame_info):
    return PatternMatch(
        summary="Infinite recursion — function calls itself without stopping",
        cause=(
            "A function called itself too many times without reaching a "
            "base case. This means your stopping condition is missing or "
            "never triggers."
        ),
        fix=(
            "Add or fix the base case:\n"
            "  def factorial(n):\n"
            "      if n <= 1: return 1  # <-- base case\n"
            "      return n * factorial(n-1)\n"
            "Also check: is the argument actually getting closer to the "
            "base case on each call?"
        ),
        confidence=0.95,
    )


# ── UnicodeDecodeError ────────────────────────────────────────────

@_register(["UnicodeDecodeError"])
def _unicode_error(exc, frame_info):
    msg = str(exc)
    return PatternMatch(
        summary="Encoding error — can't decode file as UTF-8",
        cause=(
            f"Python tried to read a file as UTF-8 but hit invalid bytes.\n"
            f"Detail: {msg}\n"
            f"The file is probably in a different encoding (GBK, Latin-1, etc.)"
        ),
        fix=(
            "Open the file with explicit encoding:\n"
            '  open("file.txt", encoding="utf-8", errors="replace")\n'
            '  # or try the actual encoding:\n'
            '  open("file.txt", encoding="gbk")'
        ),
        confidence=0.9,
    )


# ── KeyError ──────────────────────────────────────────────────────

@_register(["IndentationError", "TabError"])
def _indentation_error(exc, frame_info):
    msg = str(exc)
    if "unexpected indent" in msg:
        return PatternMatch(
            summary="Unexpected indent — too much indentation",
            cause="A line is indented more than expected. Python is strict about consistent indentation.",
            fix="Remove the extra spaces/tabs. Make sure you're not mixing tabs and spaces.",
            confidence=0.85,
        )
    if "unindent does not match" in msg:
        return PatternMatch(
            summary="Inconsistent indentation — unindent doesn't match",
            cause="When you reduce indentation, it must match an outer block's indentation level exactly.",
            fix="Align the unindented line with the corresponding outer block. Don't mix tabs and spaces.",
            confidence=0.85,
        )
    return PatternMatch(
        summary=f"Indentation error: {msg}",
        cause="Inconsistent or incorrect indentation.",
        fix="Use 4 spaces consistently. Run with `python -tt` to catch tab/space mixing.",
        confidence=0.7,
    )


# ── Main entry ────────────────────────────────────────────────────

class _LightException:
    """Lightweight exception-like object that wraps an error message."""

    def __init__(self, message: str):
        self._message = message

    def __str__(self) -> str:
        return self._message


def match_pattern(exc_type_name: str, exc_message: str, frame_info: dict) -> Optional[PatternMatch]:
    """Try to match an error against built-in patterns.

    Returns a PatternMatch if a handler is registered for the exception
    type, otherwise None.
    """
    for pat in _PATTERNS:
        if pat["exc_type"] == exc_type_name:
            try:
                exc = _LightException(exc_message)
                return pat["handler"](exc, frame_info)
            except Exception:
                continue
    return None
