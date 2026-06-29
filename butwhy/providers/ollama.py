"""
Ollama provider — for local, offline LLM explanations.

Ollama runs models locally (no API key needed). Just install
Ollama from https://ollama.com and pull a model:

    ollama pull qwen2.5-coder:7b

Then set BUTWHY_PROVIDER=ollama and why will use it automatically.
"""

from __future__ import annotations

import json
import urllib.request
import urllib.error

from . import BaseProvider


class OllamaProvider(BaseProvider):
    name = "ollama"

    def __init__(self, url: str = "http://localhost:11434",
                 model: str = "qwen2.5-coder:7b"):
        self.url = url.rstrip("/")
        self.model = model

    def is_available(self) -> bool:
        """Check if the local Ollama server is reachable."""
        try:
            req = urllib.request.Request(
                f"{self.url}/api/tags",
                method="GET",
            )
            with urllib.request.urlopen(req, timeout=3) as resp:
                return resp.status == 200
        except Exception:
            return False

    def explain(self, prompt: str, system: str = "", timeout: int = 60) -> str:
        payload = json.dumps({
            "model": self.model,
            "prompt": prompt,
            "system": system,
            "stream": False,
            "options": {
                "temperature": 0.3,
                "num_predict": 1024,
            },
        }).encode("utf-8")

        url = f"{self.url}/api/generate"
        headers = {"Content-Type": "application/json"}

        req = urllib.request.Request(url, data=payload, headers=headers, method="POST")

        try:
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                data = json.loads(resp.read().decode("utf-8"))
                return data.get("response", "").strip()
        except urllib.error.HTTPError as e:
            body = e.read().decode("utf-8", errors="replace")
            raise ConnectionError(f"Ollama API error {e.code}: {body[:200]}")
        except urllib.error.URLError as e:
            raise ConnectionError(
                f"Ollama not reachable at {self.url}. "
                f"Is `ollama serve` running? Error: {e.reason}"
            )
