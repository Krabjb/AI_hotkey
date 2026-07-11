from __future__ import annotations

from .dialogs import error as show_error
from .dialogs import notify as show_notification


def notify(summary: str, body: str = "", *, enabled: bool = True) -> None:
    if enabled:
        show_notification(summary, body)


def error(summary: str, body: str = "") -> None:
    show_error(summary, body)
