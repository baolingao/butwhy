"""
Exception hook integration — the magic behind `import butwhy`.

Replaces sys.excepthook to automatically explain uncaught exceptions.
Also provides the context manager and decorator interfaces.
"""

from __future__ import annotations

import sys
import functools
from typing import Optional, Callable, Any

from .explainer import explain_error


# ── State ─────────────────────────────────────────────────────────

_original_excepthook: Optional[Callable] = None
_is_active: bool = False


def install() -> None:
    """Install why's excepthook globally.

    This is called automatically when you `import butwhy` (unless
    BUTWHY_AUTOSTART=0 is set). It replaces sys.excepthook.
    """
    global _original_excepthook, _is_active

    if _is_active:
        return  # Already installed

    _original_excepthook = sys.excepthook
    _is_active = True
    sys.excepthook = _why_excepthook


def uninstall() -> None:
    """Restore the original sys.excepthook."""
    global _is_active

    if not _is_active:
        return

    if _original_excepthook is not None:
        sys.excepthook = _original_excepthook
    _is_active = False


def is_active() -> bool:
    """Check if why's excepthook is currently installed."""
    return _is_active


# ── The hook ──────────────────────────────────────────────────────

def _why_excepthook(exc_type, exc_value, exc_tb):
    """Custom excepthook that explains the error before crashing."""
    import traceback
    from .context import extract_frame_info
    from .config import get_config
    from . import _record_error

    # Print the original traceback first (so the error is still visible)
    if exc_tb is not None:
        traceback.print_exception(exc_type, exc_value, exc_tb)

    # Then print our explanation
    if exc_value is not None:
        try:
            # Record for butwhy.fix() and butwhy.report()
            cfg = get_config()
            frame_info = extract_frame_info(
                exc_value,
                context_lines=cfg.context_lines,
                max_var_len=cfg.max_var_len,
                show_source=cfg.show_source,
                show_vars=cfg.show_vars,
            )
            sys._butwhy_last_error = {"exc": exc_value, "frame_info": frame_info}
            _record_error(exc_value, frame_info)

            explanation = explain_error(exc_value)
            print("\n", file=sys.stderr)
            print(explanation, file=sys.stderr)
        except Exception:
            # Never let our explanation crash things further
            pass


# ── Context manager ───────────────────────────────────────────────

class _TraceContext:
    """Context manager that explains any exception within its scope.

    Usage:
        with butwhy.trace():
            risky_code()

    The exception is still re-raised, but the explanation is printed
    to stderr first.
    """

    def __init__(self, reraise: bool = True, verbose: bool = True):
        self.reraise = reraise
        self.verbose = verbose

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc_value, exc_tb):
        if exc_value is not None and self.verbose:
            try:
                explanation = explain_error(exc_value)
                print("\n", file=sys.stderr)
                print(explanation, file=sys.stderr)
            except Exception:
                pass

        if self.reraise:
            return False  # Don't suppress the exception
        else:
            return True  # Suppress it


def trace(reraise: bool = True, verbose: bool = True) -> _TraceContext:
    """Create a trace context manager.

    Args:
        reraise: If True (default), the exception is re-raised after
                 explanation. If False, it's suppressed.
        verbose: If True, print the explanation to stderr.
    """
    return _TraceContext(reraise=reraise, verbose=verbose)


# ── Decorator ─────────────────────────────────────────────────────

def explain(func: Callable) -> Callable:
    """Decorator that explains any exception raised by the function.

    Usage:
        @butwhy.explain
        def risky_function():
            return 1 / 0

    The exception is re-raised after explanation.
    """

    @functools.wraps(func)
    def wrapper(*args, **kwargs):
        try:
            return func(*args, **kwargs)
        except Exception as e:
            try:
                explanation = explain_error(e)
                import sys
                print("\n", file=sys.stderr)
                print(explanation, file=sys.stderr)
            except Exception:
                pass
            raise

    return wrapper
