"""
The explanation engine — orchestrates the three-layer fallback.

This is the brain of why. Given an exception, it:
  1. Tries AI explanation (if a provider is available)
  2. Falls back to pattern matching
  3. Falls back to enhanced traceback

It also manages caching and builds the LLM prompt with full context.
"""

from __future__ import annotations

import json
import textwrap
from typing import Optional

from .config import get_config
from .context import extract_frame_info, format_context_for_llm
from .patterns import match_pattern
from .cache import get_cached, set_cached
from .formatter import format_explanation, format_traceback_fallback
from .providers import BaseProvider
from .providers.openai import OpenAIProvider
from .providers.anthropic import AnthropicProvider
from .providers.ollama import OllamaProvider


# ── Provider factory ──────────────────────────────────────────────

_provider: Optional[BaseProvider] = None
_provider_checked: bool = False


def _get_provider() -> Optional[BaseProvider]:
    """Lazily create and cache the active LLM provider."""
    global _provider, _provider_checked
    if _provider_checked:
        return _provider
    _provider_checked = True

    cfg = get_config()
    active = cfg.resolve_provider()

    if active == "openai" and cfg.openai_api_key:
        _provider = OpenAIProvider(
            api_key=cfg.openai_api_key,
            model=cfg.openai_model,
            base_url=cfg.openai_base_url,
        )
    elif active == "anthropic" and cfg.anthropic_api_key:
        _provider = AnthropicProvider(
            api_key=cfg.anthropic_api_key,
            model=cfg.anthropic_model,
            base_url=cfg.anthropic_base_url,
        )
    elif active == "ollama":
        p = OllamaProvider(url=cfg.ollama_url, model=cfg.ollama_model)
        if p.is_available():
            _provider = p
        else:
            _provider = None
    else:
        _provider = None

    return _provider


def _reset_provider() -> None:
    """Reset the cached provider (used after config changes)."""
    global _provider, _provider_checked
    _provider = None
    _provider_checked = False


# ── Prompt building ───────────────────────────────────────────────

_SYSTEM_EN = """\
You are an expert Python debugger. Your job is to explain Python errors \
in plain, friendly language. You are given an error and its source context.

Respond in this exact JSON format (no markdown fences, no extra text):
{"summary": "one-line description of the problem", \
"cause": "2-3 sentences explaining WHY it happened, referencing the \
actual variable values when relevant", \
"fix": "specific, actionable fix with code example"}

Keep it concise. Be specific about the actual values that caused the error. \
Do not give generic advice — reference the real variables and line numbers."""

_SYSTEM_ZH = """\
You are an expert Python debugger. Your job is to explain Python errors \
in plain, friendly Chinese (Simplified). You are given an error and its \
source context.

Respond in this exact JSON format (no markdown fences, no extra text):
{"summary": "一行话描述问题", \
"cause": "2-3句话解释为什么出错，要引用实际的变量值", \
"fix": "具体可操作的修复方案，包含代码示例"}

Keep it concise. Be specific about the actual values that caused the error. \
Do not give generic advice — reference the real variables and line numbers."""


def _build_prompt(exc: BaseException, frame_info: dict, language: str = "en") -> str:
    """Build the LLM prompt with full error context."""
    exc_type = type(exc).__name__
    exc_msg = str(exc)

    context_str = format_context_for_llm(frame_info)

    if language == "zh":
        prompt = f"""以下是一个 Python 错误，请解释原因并给出修复方案。

错误类型: {exc_type}
错误信息: {exc_msg}

{context_str}

请按 JSON 格式回复，包含 summary, cause, fix 三个字段。"""
    else:
        prompt = f"""Here is a Python error. Explain why it happened and how to fix it.

Error type: {exc_type}
Error message: {exc_msg}

{context_str}

Respond in JSON format with summary, cause, and fix fields."""

    return prompt


def _parse_ai_response(text: str) -> Optional[dict]:
    """Parse the AI's JSON response. Returns dict or None."""
    # Strip markdown fences if present
    text = text.strip()
    if text.startswith("```"):
        lines = text.split("\n")
        # Remove first and last fence lines
        lines = [l for l in lines if not l.strip().startswith("```")]
        text = "\n".join(lines)

    try:
        data = json.loads(text)
        if "summary" in data and "fix" in data:
            return data
    except json.JSONDecodeError:
        # Try to extract JSON from the text
        import re
        m = re.search(r'\{[^{}]*"summary"[^{}]*\}', text, re.DOTALL)
        if m:
            try:
                return json.loads(m.group())
            except json.JSONDecodeError:
                pass

    return None


# ── Main entry ────────────────────────────────────────────────────

def explain_error(exc: BaseException) -> str:
    """Explain an exception using the three-layer fallback.

    Returns a formatted string ready for terminal output.
    """
    cfg = get_config()

    # Extract context
    frame_info = extract_frame_info(
        exc,
        context_lines=cfg.context_lines,
        max_var_len=cfg.max_var_len,
        show_source=cfg.show_source,
        show_vars=cfg.show_vars,
    )

    exc_type = type(exc).__name__
    exc_msg = str(exc)
    source_line = frame_info.get("source_line", "")
    local_vars = frame_info.get("local_vars", {})

    # ── Layer 1: AI explanation ──
    provider = _get_provider()
    if provider and provider.is_available():
        # Check cache
        if cfg.cache:
            cache_dir = cfg.cache_dir or _default_cache_dir()
            cached = get_cached(exc_type, exc_msg, source_line, local_vars, cache_dir)
            if cached:
                try:
                    data = json.loads(cached)
                    return format_explanation(
                        exc_type, exc_msg, frame_info,
                        summary=data.get("summary", ""),
                        cause=data.get("cause", ""),
                        fix=data.get("fix", ""),
                        source="ai",
                        language=cfg.language,
                    )
                except (json.JSONDecodeError, KeyError):
                    pass

        # Call AI
        try:
            system = _SYSTEM_ZH if cfg.language == "zh" else _SYSTEM_EN
            prompt = _build_prompt(exc, frame_info, cfg.language)
            raw = provider.explain(prompt, system=system, timeout=cfg.timeout)

            parsed = _parse_ai_response(raw)
            if parsed:
                result = format_explanation(
                    exc_type, exc_msg, frame_info,
                    summary=parsed.get("summary", ""),
                    cause=parsed.get("cause", ""),
                    fix=parsed.get("fix", ""),
                    source="ai",
                    language=cfg.language,
                )

                # Cache it
                if cfg.cache:
                    cache_dir = cfg.cache_dir or _default_cache_dir()
                    set_cached(exc_type, exc_msg, source_line, local_vars,
                               json.dumps(parsed, ensure_ascii=False), cache_dir)

                return result
        except Exception:
            # AI failed — fall through to pattern matching
            pass

    # ── Layer 2: Pattern matching ──
    match = match_pattern(exc_type, exc_msg, frame_info)
    if match:
        return format_explanation(
            exc_type, exc_msg, frame_info,
            summary=match.summary,
            cause=match.cause,
            fix=match.fix,
            source="pattern",
            confidence=match.confidence,
            language=cfg.language,
        )

    # ── Layer 3: Enhanced traceback ──
    return format_traceback_fallback(exc, frame_info)


def _default_cache_dir() -> str:
    """Get the default cache directory."""
    import tempfile
    import os
    d = os.path.join(tempfile.gettempdir(), "butwhy_cache")
    try:
        os.makedirs(d, exist_ok=True)
    except OSError:
        pass
    return d
