from __future__ import annotations

import fcntl
import json
import os
from pathlib import Path
import time

from .session_cache import cache_dir


def is_duplicate_action(
    action: str,
    window_ms: int,
    *,
    path: Path | None = None,
    now_ms: float | None = None,
) -> bool:
    if window_ms <= 0:
        return False

    target = path or cache_dir() / "debounce.json"
    current = now_ms if now_ms is not None else time.monotonic_ns() / 1_000_000
    try:
        target.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
        os.chmod(target.parent, 0o700)
        with target.open("a+", encoding="utf-8") as state_file:
            os.chmod(target, 0o600)
            fcntl.flock(state_file.fileno(), fcntl.LOCK_EX)
            state_file.seek(0)
            try:
                values = json.load(state_file)
            except (json.JSONDecodeError, TypeError):
                values = {}
            if not isinstance(values, dict):
                values = {}

            previous = values.get(action)
            duplicate = isinstance(previous, (int, float)) and 0 <= current - previous < window_ms
            if not duplicate:
                values[action] = current
                state_file.seek(0)
                state_file.truncate()
                json.dump(values, state_file)
                state_file.flush()
                os.fsync(state_file.fileno())
            return duplicate
    except OSError:
        return False
