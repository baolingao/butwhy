"""Tests for the pattern matching module."""

import pytest
import butwhy
from butwhy.patterns import match_pattern


def _make_frame_info(source_line="", local_vars=None, file="test.py", lineno=1):
    return {
        "file": file,
        "lineno": lineno,
        "func": "<module>",
        "source_line": source_line,
        "source_context": [],
        "local_vars": local_vars or {},
        "traceback_text": "",
    }


def test_name_error():
    frame = _make_frame_info("print(undefined_variable)")
    result = match_pattern("NameError", "name 'undefined_variable' is not defined", frame)
    assert result is not None
    assert "undefined_variable" in result.summary
    assert result.confidence >= 0.8


def test_key_error():
    frame = _make_frame_info("print(d['email'])", {"d": {"value": "{'name': 'Alice'}", "type": "dict"}})
    result = match_pattern("KeyError", "'email'", frame)
    assert result is not None
    assert "email" in result.summary
    assert result.confidence >= 0.9


def test_zero_division():
    frame = _make_frame_info("result = 100 / x", {"x": {"value": "0", "type": "int"}})
    result = match_pattern("ZeroDivisionError", "division by zero", frame)
    assert result is not None
    assert "zero" in result.summary.lower()
    assert result.confidence >= 0.9


def test_index_error():
    frame = _make_frame_info("print(items[5])", {"items": {"value": "[1, 2, 3]", "type": "list"}})
    result = match_pattern("IndexError", "list index out of range", frame)
    assert result is not None
    assert "index" in result.summary.lower()
    assert result.confidence >= 0.9


def test_attribute_error_nonetype():
    frame = _make_frame_info("result = data.split(',')", {"data": {"value": "None", "type": "NoneType"}})
    result = match_pattern("AttributeError", "'NoneType' object has no attribute 'split'", frame)
    assert result is not None
    assert "split" in result.summary
    assert result.confidence >= 0.9


def test_attribute_error_general():
    frame = _make_frame_info("x.trim()")
    result = match_pattern("AttributeError", "'str' object has no attribute 'trim'", frame)
    assert result is not None
    assert "str" in result.summary
    assert "trim" in result.summary


def test_type_error_unsupported_operand():
    frame = _make_frame_info("x + y")
    result = match_pattern("TypeError", "unsupported operand type(s) for +: 'int' and 'str'", frame)
    assert result is not None
    assert "+" in result.summary or "int" in result.summary


def test_type_error_missing_arg():
    frame = _make_frame_info("func(1)")
    result = match_pattern("TypeError", "missing 1 required positional argument: 'b'", frame)
    assert result is not None
    assert "argument" in result.summary.lower()


def test_value_error_int_conversion():
    frame = _make_frame_info("int(s)", {"s": {"value": "'abc'", "type": "str"}})
    result = match_pattern("ValueError", "invalid literal for int() with base 10: 'abc'", frame)
    assert result is not None
    assert "int" in result.summary.lower() or "convert" in result.summary.lower()


def test_value_error_unpack_too_few():
    frame = _make_frame_info("a, b = get_pair()")
    result = match_pattern("ValueError", "not enough values to unpack (expected 2, got 1)", frame)
    assert result is not None
    assert "unpack" in result.summary.lower()


def test_import_error_known_module():
    """ImportError should suggest the correct pip install command."""
    frame = _make_frame_info("import cv2")
    result = match_pattern("ModuleNotFoundError", "No module named 'cv2'", frame)
    assert result is not None
    assert "opencv-python" in result.fix
    assert "pip install" in result.fix


def test_import_error_pil():
    frame = _make_frame_info("from PIL import Image")
    result = match_pattern("ModuleNotFoundError", "No module named 'PIL'", frame)
    assert result is not None
    assert "Pillow" in result.fix


def test_file_not_found():
    frame = _make_frame_info("open('/tmp/nonexistent.txt')")
    result = match_pattern("FileNotFoundError", "[Errno 2] No such file or directory: '/tmp/nonexistent.txt'", frame)
    assert result is not None
    assert "/tmp/nonexistent.txt" in result.cause
    assert result.confidence >= 0.9


def test_recursion_error():
    frame = _make_frame_info("factorial(n)")
    result = match_pattern("RecursionError", "maximum recursion depth exceeded", frame)
    assert result is not None
    assert "recursion" in result.summary.lower()


def test_unicode_decode_error():
    frame = _make_frame_info("open('file.txt').read()")
    result = match_pattern("UnicodeDecodeError", "'utf-8' codec can't decode byte 0xff in position 0", frame)
    assert result is not None
    assert "encoding" in result.summary.lower() or "decode" in result.summary.lower()


def test_unsupported_error_returns_none():
    """Errors with no registered pattern should return None."""
    frame = _make_frame_info("something()")
    result = match_pattern("SomeWeirdError", "something weird happened", frame)
    assert result is None


def test_syntax_error_missing_colon():
    frame = _make_frame_info("if x > 0", {}, "test.py", 1)
    result = match_pattern("SyntaxError", "invalid syntax", frame)
    assert result is not None
    # The handler checks for missing colon


def test_syntax_error_unexpected_eof():
    frame = _make_frame_info("")
    result = match_pattern("SyntaxError", "unexpected EOF while parsing", frame)
    assert result is not None
    assert "EOF" in result.summary or "bracket" in result.cause.lower() or "end" in result.cause.lower()
