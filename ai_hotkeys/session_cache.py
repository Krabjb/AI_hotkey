from __future__ import annotations

from dataclasses import asdict, dataclass
import hashlib
import json
import os
from pathlib import Path
import tempfile
import time


APP_DIR_NAME = "ai-hotkeys"
CACHE_FILENAME = "session.json"


@dataclass(frozen=True)
class SessionState:
    last_source: str = ""
    last_source_hash: str = ""
    last_generated_prompt_hash: str = ""
    updated_at: float = 0.0


def text_hash(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def cache_dir() -> Path:
    runtime_dir = os.environ.get("XDG_RUNTIME_DIR")
    base = Path(runtime_dir) if runtime_dir else Path("/tmp") / f"ai-hotkeys-{os.getuid()}"
    return base / APP_DIR_NAME if runtime_dir else base


def cache_path() -> Path:
    return cache_dir() / CACHE_FILENAME


def load_state(path: Path | None = None) -> SessionState:
    target = path or cache_path()
    try:
        data = json.loads(target.read_text(encoding="utf-8"))
    except (OSError, ValueError, TypeError):
        return SessionState()

    if not isinstance(data, dict):
        return SessionState()
    try:
        return SessionState(
            last_source=str(data.get("last_source", "")),
            last_source_hash=str(data.get("last_source_hash", "")),
            last_generated_prompt_hash=str(data.get("last_generated_prompt_hash", "")),
            updated_at=float(data.get("updated_at", 0.0) or 0.0),
        )
    except (TypeError, ValueError):
        return SessionState()


def save_source(text: str, path: Path | None = None) -> SessionState:
    current = load_state(path)
    state = SessionState(
        last_source=text,
        last_source_hash=text_hash(text),
        last_generated_prompt_hash=current.last_generated_prompt_hash,
        updated_at=time.time(),
    )
    _save_state(state, path)
    return state


def save_generated(text: str, path: Path | None = None) -> SessionState:
    current = load_state(path)
    state = SessionState(
        last_source=current.last_source,
        last_source_hash=current.last_source_hash,
        last_generated_prompt_hash=text_hash(text),
        updated_at=time.time(),
    )
    _save_state(state, path)
    return state


def is_last_generated(text: str, state: SessionState | None = None) -> bool:
    current = state or load_state()
    return bool(text and current.last_generated_prompt_hash == text_hash(text))


def _save_state(state: SessionState, path: Path | None = None) -> None:
    target = path or cache_path()
    target.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
    os.chmod(target.parent, 0o700)
    fd, temp_name = tempfile.mkstemp(prefix=".session.", dir=target.parent)
    temp_path = Path(temp_name)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as cache_file:
            json.dump(asdict(state), cache_file, ensure_ascii=False)
            cache_file.flush()
            os.fsync(cache_file.fileno())
        os.chmod(temp_path, 0o600)
        os.replace(temp_path, target)
    finally:
        temp_path.unlink(missing_ok=True)
