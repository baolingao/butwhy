"""
Configuration and provider auto-detection for why.

Why has zero required configuration. It auto-detects available
LLM providers from environment variables and falls back to
built-in pattern matching when no provider is available.
"""

from __future__ import annotations

import os
from dataclasses import dataclass, field
from typing import Optional


@dataclass
class WhyConfig:
    """Runtime configuration for why.

    All fields have sensible defaults. Users can override via
    environment variables or by constructing a custom config
    and passing it to ``why.init()``.
    """

    # Provider settings
    provider: str = "auto"  # auto | openai | anthropic | ollama | patterns

    # OpenAI
    openai_api_key: Optional[str] = None
    openai_model: str = "gpt-4o-mini"
    openai_base_url: str = "https://api.openai.com/v1"

    # Anthropic
    anthropic_api_key: Optional[str] = None
    anthropic_model: str = "claude-3-5-sonnet-20241022"
    anthropic_base_url: str = "https://api.anthropic.com"

    # Ollama (local)
    ollama_url: str = "http://localhost:11434"
    ollama_model: str = "qwen2.5-coder:7b"

    # Behavior
    language: str = "en"  # en | zh
    cache: bool = True
    cache_dir: str = ""
    show_source: bool = True
    show_vars: bool = True
    show_fix: bool = True
    context_lines: int = 5
    max_var_len: int = 200
    timeout: int = 30

    # Internal
    _active_provider: str = field(default="", init=False, repr=False)

    @classmethod
    def from_env(cls) -> "WhyConfig":
        """Build config from environment variables."""
        cfg = cls()

        cfg.openai_api_key = os.environ.get("OPENAI_API_KEY")
        cfg.anthropic_api_key = os.environ.get("ANTHROPIC_API_KEY")

        if v := os.environ.get("BUTWHY_PROVIDER"):
            cfg.provider = v
        if v := os.environ.get("BUTWHY_LANGUAGE"):
            cfg.language = v
        if v := os.environ.get("BUTWHY_MODEL"):
            # Set model for whichever provider is active
            if cfg.provider == "openai":
                cfg.openai_model = v
            elif cfg.provider == "anthropic":
                cfg.anthropic_model = v
            elif cfg.provider == "ollama":
                cfg.ollama_model = v
        if v := os.environ.get("BUTWHY_CACHE_DIR"):
            cfg.cache_dir = v
        if v := os.environ.get("OPENAI_BASE_URL"):
            cfg.openai_base_url = v
        if v := os.environ.get("OLLAMA_URL"):
            cfg.ollama_url = v
        if v := os.environ.get("OLLAMA_MODEL"):
            cfg.ollama_model = v

        if v := os.environ.get("BUTWHY_TIMEOUT"):
            try:
                cfg.timeout = int(v)
            except ValueError:
                pass

        return cfg

    def resolve_provider(self) -> str:
        """Determine which provider to actually use.

        Resolution order when provider == 'auto':
            1. OpenAI  (if OPENAI_API_KEY is set)
            2. Anthropic (if ANTHROPIC_API_KEY is set)
            3. Ollama  (if local server is reachable — checked lazily)
            4. patterns (built-in, always available)
        """
        if self.provider != "auto":
            self._active_provider = self.provider
            return self.provider

        if self.openai_api_key:
            self._active_provider = "openai"
        elif self.anthropic_api_key:
            self._active_provider = "anthropic"
        else:
            # Ollama is checked lazily at call time; default to patterns
            # so we never block on a network request during import.
            self._active_provider = "patterns"

        return self._active_provider


# ── Global singleton ──────────────────────────────────────────────

_config: Optional[WhyConfig] = None


def get_config() -> WhyConfig:
    """Return the active global config, creating it from env if needed."""
    global _config
    if _config is None:
        _config = WhyConfig.from_env()
    return _config


def set_config(cfg: WhyConfig) -> None:
    """Override the global config."""
    global _config
    _config = cfg
