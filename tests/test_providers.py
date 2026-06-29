"""Tests for providers (mocked, no real API calls)."""

import json
import pytest
from unittest.mock import patch, MagicMock
from urllib.error import URLError, HTTPError
from io import BytesIO

from butwhy.providers.openai import OpenAIProvider
from butwhy.providers.anthropic import AnthropicProvider
from butwhy.providers.ollama import OllamaProvider


def test_openai_provider_creation():
    p = OpenAIProvider(api_key="sk-test")
    assert p.name == "openai"
    assert p.is_available()


def test_openai_provider_no_key():
    p = OpenAIProvider(api_key="")
    assert not p.is_available()


def test_openai_provider_explain_success():
    p = OpenAIProvider(api_key="sk-test")

    mock_response = {
        "choices": [{"message": {"content": '{"summary":"test","cause":"test","fix":"test"}'}}]
    }

    with patch("urllib.request.urlopen") as mock_urlopen:
        mock_ctx = MagicMock()
        mock_ctx.__enter__ = MagicMock(return_value=mock_ctx)
        mock_ctx.read = MagicMock(return_value=json.dumps(mock_response).encode())
        mock_ctx.status = 200
        mock_urlopen.return_value = mock_ctx

        result = p.explain("test prompt")
        assert "test" in result


def test_openai_provider_http_error():
    p = OpenAIProvider(api_key="sk-test")

    with patch("urllib.request.urlopen") as mock_urlopen:
        mock_urlopen.side_effect = HTTPError(
            "http://test", 401, "Unauthorized", {}, BytesIO(b'{"error": "bad key"}')
        )
        with pytest.raises(ConnectionError):
            p.explain("test")


def test_anthropic_provider_creation():
    p = AnthropicProvider(api_key="sk-test")
    assert p.name == "anthropic"
    assert p.is_available()


def test_anthropic_provider_explain_success():
    p = AnthropicProvider(api_key="sk-test")

    mock_response = {
        "content": [{"text": '{"summary":"test","cause":"test","fix":"test"}'}]
    }

    with patch("urllib.request.urlopen") as mock_urlopen:
        mock_ctx = MagicMock()
        mock_ctx.__enter__ = MagicMock(return_value=mock_ctx)
        mock_ctx.read = MagicMock(return_value=json.dumps(mock_response).encode())
        mock_ctx.status = 200
        mock_urlopen.return_value = mock_ctx

        result = p.explain("test prompt")
        assert "test" in result


def test_ollama_provider_creation():
    p = OllamaProvider(url="http://localhost:11434", model="test-model")
    assert p.name == "ollama"


def test_ollama_provider_not_available():
    p = OllamaProvider(url="http://localhost:99999")
    assert not p.is_available()


def test_ollama_provider_explain_success():
    p = OllamaProvider(url="http://localhost:11434")

    mock_response = {"response": '{"summary":"test","cause":"test","fix":"test"}'}

    with patch("urllib.request.urlopen") as mock_urlopen:
        mock_ctx = MagicMock()
        mock_ctx.__enter__ = MagicMock(return_value=mock_ctx)
        mock_ctx.read = MagicMock(return_value=json.dumps(mock_response).encode())
        mock_ctx.status = 200
        mock_urlopen.return_value = mock_ctx

        result = p.explain("test prompt")
        assert "test" in result
