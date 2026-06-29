"""Tests for the core API — install, trace, explain, config."""

import pytest
import sys
import butwhy
from butwhy.config import WhyConfig, get_config, set_config
from butwhy.hook import install, uninstall, is_active
from butwhy.explainer import explain_error
from butwhy.context import extract_frame_info
from butwhy.formatter import format_explanation, format_traceback_fallback
from butwhy.cache import _cache_key, get_cached, set_cached, clear_cache
import tempfile
import os


# ── Config tests ──

def test_config_defaults():
    cfg = WhyConfig()
    assert cfg.provider == "auto"
    assert cfg.language == "en"
    assert cfg.cache is True


def test_config_from_env(monkeypatch):
    monkeypatch.setenv("BUTWHY_PROVIDER", "openai")
    monkeypatch.setenv("BUTWHY_LANGUAGE", "zh")
    monkeypatch.setenv("OPENAI_API_KEY", "sk-test")
    cfg = WhyConfig.from_env()
    assert cfg.provider == "openai"
    assert cfg.language == "zh"
    assert cfg.openai_api_key == "sk-test"


def test_config_resolve_provider_auto_openai(monkeypatch):
    monkeypatch.setenv("OPENAI_API_KEY", "sk-test")
    cfg = WhyConfig.from_env()
    assert cfg.resolve_provider() == "openai"


def test_config_resolve_provider_auto_no_key():
    cfg = WhyConfig()
    cfg.openai_api_key = None
    cfg.anthropic_api_key = None
    assert cfg.resolve_provider() == "patterns"


def test_set_get_config():
    cfg = WhyConfig(language="zh")
    set_config(cfg)
    assert get_config().language == "zh"
    # Reset
    set_config(WhyConfig())


# ── Hook tests ──

def test_install_uninstall():
    # Ensure clean state first (import butwhy auto-installs)
    uninstall()
    original = sys.excepthook
    install()
    assert is_active()
    assert sys.excepthook != original
    uninstall()
    assert not is_active()
    assert sys.excepthook == original


def test_install_idempotent():
    install()
    hook1 = sys.excepthook
    install()  # should not double-install
    assert sys.excepthook == hook1
    uninstall()


# ── Context extraction tests ──

def test_extract_frame_info():
    try:
        x = 42
        raise ValueError("test error")
    except ValueError as e:
        info = extract_frame_info(e)
        assert info["lineno"] > 0
        assert "x" in info["local_vars"]
        assert info["local_vars"]["x"]["type"] == "int"
        assert info["local_vars"]["x"]["value"] == "42"


def test_extract_frame_info_no_traceback():
    e = ValueError("no traceback")
    info = extract_frame_info(e)
    assert info["file"] == "<unknown>"
    assert info["lineno"] == 0


# ── Explainer tests ──

def test_explain_error_pattern_match():
    """Without an API key, should fall back to pattern matching."""
    set_config(WhyConfig())  # No API key
    try:
        raise ZeroDivisionError("division by zero")
    except ZeroDivisionError as e:
        result = explain_error(e)
        assert "zero" in result.lower()
        assert "pattern" in result.lower()


def test_explain_error_keyerror():
    set_config(WhyConfig())
    try:
        d = {}
        _ = d["missing"]
    except KeyError as e:
        result = explain_error(e)
        assert "missing" in result.lower()


def test_explain_error_fallback_traceback():
    """Unknown error type should get enhanced traceback."""
    set_config(WhyConfig())
    try:
        raise RuntimeError("something weird")
    except RuntimeError as e:
        result = explain_error(e)
        assert "RuntimeError" in result
        assert "something weird" in result


# ── Formatter tests ──

def test_format_explanation():
    frame_info = {
        "file": "test.py",
        "lineno": 10,
        "func": "test_func",
        "source_line": "x.split(',')",
        "source_context": ["   8 | def test():", ">>> 9 |     x.split(',')", "  10 |     pass"],
        "local_vars": {"x": {"value": "None", "type": "NoneType"}},
        "traceback_text": "",
    }
    result = format_explanation(
        "AttributeError", "'NoneType' object has no attribute 'split'",
        frame_info,
        summary="test summary",
        cause="test cause",
        fix="test fix",
        source="pattern",
        confidence=0.9,
    )
    assert "AttributeError" in result
    assert "test summary" in result
    assert "test cause" in result
    assert "test fix" in result


def test_format_traceback_fallback():
    try:
        raise ValueError("fallback test")
    except ValueError as e:
        info = extract_frame_info(e)
        result = format_traceback_fallback(e, info)
        assert "ValueError" in result
        assert "fallback test" in result


# ── Cache tests ──

def test_cache_key_stability():
    vars1 = {"x": {"value": "1", "type": "int"}}
    vars2 = {"x": {"value": "1", "type": "int"}}
    key1 = _cache_key("ValueError", "test", "x = 1", vars1)
    key2 = _cache_key("ValueError", "test", "x = 1", vars2)
    assert key1 == key2


def test_cache_key_differs():
    vars1 = {"x": {"value": "1", "type": "int"}}
    vars2 = {"x": {"value": "2", "type": "int"}}
    key1 = _cache_key("ValueError", "test", "x = 1", vars1)
    key2 = _cache_key("ValueError", "test", "x = 1", vars2)
    assert key1 != key2


def test_cache_set_get():
    tmpdir = tempfile.mkdtemp()
    vars = {"x": {"value": "0", "type": "int"}}
    set_cached("ZeroDivisionError", "division by zero", "1/x", vars,
               '{"summary":"test"}', tmpdir)
    result = get_cached("ZeroDivisionError", "division by zero", "1/x", vars, tmpdir)
    assert result is not None
    assert "test" in result

    # Different key should miss
    result = get_cached("TypeError", "different", "1/x", vars, tmpdir)
    assert result is None

    clear_cache(tmpdir)


# ── butwhy.this test ──

def test_why_this():
    text = str(butwhy.this)
    assert "Zen of Why" in text
    assert "why tells you why" in text


# ── Decorator test ──

def test_explain_decorator(capsys):
    @butwhy.explain
    def divide(a, b):
        return a / b

    with pytest.raises(ZeroDivisionError):
        divide(10, 0)

    captured = capsys.readouterr()
    assert "zero" in captured.err.lower() or "division" in captured.err.lower()


# ── Context manager test ──

def test_trace_context_reraise():
    with pytest.raises(ZeroDivisionError):
        with butwhy.trace():
            1 / 0


def test_trace_context_suppress():
    with butwhy.trace(reraise=False):
        1 / 0
    # If we get here, the exception was suppressed


# ── report() test ──

def test_report_empty():
    # Clear any previous stats
    from butwhy import _error_stats
    _error_stats.clear()
    result = butwhy.report()
    assert "No errors" in result
