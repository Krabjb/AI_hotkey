from __future__ import annotations

from dataclasses import dataclass

from .auto_copy import copy_selected_text
from .clipboard import ClipboardError, read_primary_text, read_text
from .config import Config
from .session_cache import SessionState, is_last_generated, load_state, save_source, text_hash


@dataclass(frozen=True)
class SelectedText:
    text: str
    source: str
    fresh: bool
    fallback_used: bool = False
    fallback_reason: str = ""


def acquire_text(config: Config, *, fresh_only: bool = False) -> SelectedText | None:
    state = load_state()
    auto_copy_reason = ""

    primary = _read_primary()
    if _usable(primary, state):
        if text_hash(primary) != state.last_source_hash:
            _save_source_safely(primary)
            return SelectedText(primary, "primary", True)
        if not fresh_only and state.last_source.strip():
            return SelectedText(state.last_source, "session-cache", False)

    if config.auto_copy:
        copied = copy_selected_text(config)
        if copied.attempted and _usable(copied.text, state):
            _save_source_safely(copied.text)
            return SelectedText(copied.text, f"auto-copy:{copied.backend}", True)
        auto_copy_reason = copied.reason

    if fresh_only:
        return None

    clipboard = _read_clipboard()
    if not clipboard.strip():
        return None

    if is_last_generated(clipboard, state):
        if state.last_source.strip():
            return SelectedText(
                state.last_source,
                "session-cache",
                False,
                bool(auto_copy_reason),
                auto_copy_reason,
            )
        return None

    _save_source_safely(clipboard)
    return SelectedText(
        clipboard,
        "clipboard",
        False,
        bool(auto_copy_reason),
        auto_copy_reason,
    )


def _usable(text: str, state: SessionState) -> bool:
    return bool(text.strip()) and not is_last_generated(text, state)


def _read_primary() -> str:
    try:
        return read_primary_text()
    except ClipboardError:
        return ""


def _read_clipboard() -> str:
    try:
        return read_text()
    except ClipboardError:
        return ""


def _save_source_safely(text: str) -> None:
    try:
        save_source(text)
    except OSError:
        # Runtime cache improves consecutive actions but must not block v1 fallback.
        return
