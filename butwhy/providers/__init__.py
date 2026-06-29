"""
Base provider interface for L-powered error explanations.

All providers implement a single method: ``explain(prompt) -> str``.
This keeps the abstraction minimal and makes adding new providers trivial.
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Optional


class BaseProvider(ABC):
    """Abstract base for LLM providers."""

    name: str = "base"

    @abstractmethod
    def explain(self, prompt: str, system: str = "", timeout: int = 30) -> str:
        """Generate an explanation for the given prompt.

        Returns the model's text response. Should raise on failure
        so the caller can fall back to pattern matching.
        """
        ...

    def is_available(self) -> bool:
        """Check if this provider is ready to use."""
        return True
