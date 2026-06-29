"""
OpenAI-compatible provider — uses urllib, zero dependencies.

Works with any OpenAI-compatible API (OpenAI, Azure, Together,
Groq, Deepseek, etc.) by setting base_url.
"""

from __future__ import annotations

import json
import urllib.request
import urllib.error
from typing import Optional

from . import BaseProvider


class OpenAIProvider(BaseProvider):
    name = "openai"

    def __init__(self, api_key: str, model: str = "gpt-4o-mini",
                 base_url: str = "https://api.openai.com/v1"):
        self.api_key = api_key
        self.model = model
        self.base_url = base_url.rstrip("/")

    def is_available(self) -> bool:
        return bool(self.api_key)

    def explain(self, prompt: str, system: str = "", timeout: int = 30) -> str:
        messages = []
        if system:
            messages.append({"role": "system", "content": system})
        messages.append({"role": "user", "content": prompt})

        payload = json.dumps({
            "model": self.model,
            "messages": messages,
            "temperature": 0.3,
            "max_tokens": 1024,
        }).encode("utf-8")

        url = f"{self.base_url}/chat/completions"
        headers = {
            "Content-Type": "application/json",
            "Authorization": f"Bearer {self.api_key}",
        }

        req = urllib.request.Request(url, data=payload, headers=headers, method="POST")

        try:
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                data = json.loads(resp.read().decode("utf-8"))
                return data["choices"][0]["message"]["content"].strip()
        except urllib.error.HTTPError as e:
            body = e.read().decode("utf-8", errors="replace")
            raise ConnectionError(f"OpenAI API error {e.code}: {body[:200]}")
        except urllib.error.URLError as e:
            raise ConnectionError(f"OpenAI connection failed: {e.reason}")
