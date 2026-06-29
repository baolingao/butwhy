"""
Anthropic Claude provider — uses urllib, zero dependencies.
"""

from __future__ import annotations

import json
import urllib.request
import urllib.error

from . import BaseProvider


class AnthropicProvider(BaseProvider):
    name = "anthropic"

    def __init__(self, api_key: str, model: str = "claude-3-5-sonnet-20241022",
                 base_url: str = "https://api.anthropic.com"):
        self.api_key = api_key
        self.model = model
        self.base_url = base_url.rstrip("/")

    def is_available(self) -> bool:
        return bool(self.api_key)

    def explain(self, prompt: str, system: str = "", timeout: int = 30) -> str:
        payload = json.dumps({
            "model": self.model,
            "max_tokens": 1024,
            "temperature": 0.3,
            "system": system if system else None,
            "messages": [{"role": "user", "content": prompt}],
        }).encode("utf-8")

        url = f"{self.base_url}/v1/messages"
        headers = {
            "Content-Type": "application/json",
            "x-api-key": self.api_key,
            "anthropic-version": "2023-06-01",
        }

        req = urllib.request.Request(url, data=payload, headers=headers, method="POST")

        try:
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                data = json.loads(resp.read().decode("utf-8"))
                return data["content"][0]["text"].strip()
        except urllib.error.HTTPError as e:
            body = e.read().decode("utf-8", errors="replace")
            raise ConnectionError(f"Anthropic API error {e.code}: {body[:200]}")
        except urllib.error.URLError as e:
            raise ConnectionError(f"Anthropic connection failed: {e.reason}")
