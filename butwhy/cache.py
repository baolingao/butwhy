"""
On-disk caching for AI explanations.

Caches by a hash of (exception_type + message + source_line + local_vars).
This avoids redundant API calls when the same error keeps firing
(e.g. in a loop or across repeated runs).
"""

from __future__ import annotations

import hashlib
import json
import os
import time
from typing import Optional


def _cache_key(exc_type: str, message: str, source_line: str, local_vars: dict) -> str:
    """Generate a stable cache key from the error signature."""
    # Include a compact representation of local var types+values
    var_sig = json.dumps(
        {k: {"t": v["type"], "v": v["value"][:50]} for k, v in local_vars.items()},
        sort_keys=True,
    )
    raw = f"{exc_type}|{message}|{source_line}|{var_sig}"
    return hashlib.sha256(raw.encode()).hexdigest()[:16]


def _cache_path(cache_dir: str, key: str) -> str:
    return os.path.join(cache_dir, f"why_{key}.json")


def get_cached(
    exc_type: str,
    message: str,
    source_line: str,
    local_vars: dict,
    cache_dir: str,
    ttl: int = 86400 * 7,  # 7 days
) -> Optional[str]:
    """Retrieve a cached explanation if it exists and hasn't expired."""
    if not cache_dir:
        return None

    key = _cache_key(exc_type, message, source_line, local_vars)
    path = _cache_path(cache_dir, key)

    if not os.path.exists(path):
        return None

    try:
        with open(path, "r", encoding="utf-8") as f:
            data = json.load(f)
        if time.time() - data.get("ts", 0) > ttl:
            return None
        return data.get("explanation")
    except (json.JSONDecodeError, OSError):
        return None


def set_cached(
    exc_type: str,
    message: str,
    source_line: str,
    local_vars: dict,
    explanation: str,
    cache_dir: str,
) -> None:
    """Store an explanation in the cache."""
    if not cache_dir:
        return

    try:
        os.makedirs(cache_dir, exist_ok=True)
    except OSError:
        return

    key = _cache_key(exc_type, message, source_line, local_vars)
    path = _cache_path(cache_dir, key)

    try:
        with open(path, "w", encoding="utf-8") as f:
            json.dump(
                {"ts": time.time(), "explanation": explanation, "key": key},
                f,
                ensure_ascii=False,
            )
    except OSError:
        pass


def clear_cache(cache_dir: str) -> int:
    """Clear all cached explanations. Returns the number of files removed."""
    if not cache_dir or not os.path.isdir(cache_dir):
        return 0

    count = 0
    for fname in os.listdir(cache_dir):
        if fname.startswith("why_") and fname.endswith(".json"):
            try:
                os.remove(os.path.join(cache_dir, fname))
                count += 1
            except OSError:
                pass
    return count
