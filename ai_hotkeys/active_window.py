from __future__ import annotations

from dataclasses import dataclass
import re
import subprocess

from .runtime import WAYLAND, X11, session_type, tool_path


@dataclass(frozen=True)
class ActiveWindow:
    app_id: str
    title: str = ""
    backend: str = ""


def get_active_window() -> ActiveWindow | None:
    current = session_type()
    if current == WAYLAND and tool_path("kdotool"):
        app_id = _run_output(["kdotool", "getactivewindow", "getwindowclassname"])
        title = _run_output(["kdotool", "getactivewindow", "getwindowname"])
        if app_id or title:
            return ActiveWindow(app_id=app_id, title=title, backend="kdotool")

    if current == X11 and tool_path("xdotool"):
        app_id = _run_output(["xdotool", "getactivewindow", "getwindowclassname"])
        title = _run_output(["xdotool", "getactivewindow", "getwindowname"])
        if app_id or title:
            return ActiveWindow(app_id=app_id, title=title, backend="xdotool")

    return None


def is_terminal(window: ActiveWindow, terminal_app_ids: tuple[str, ...]) -> bool:
    haystack = _normalize(f"{window.app_id} {window.title}")
    padded = f" {haystack} "
    return any(
        bool(needle) and f" {needle} " in padded
        for needle in (_normalize(app_id) for app_id in terminal_app_ids)
    )


def _normalize(value: str) -> str:
    return re.sub(r"[^a-z0-9]+", " ", value.casefold()).strip()


def _run_output(command: list[str]) -> str:
    try:
        result = subprocess.run(
            command,
            check=False,
            capture_output=True,
            text=True,
            timeout=2,
        )
    except (OSError, subprocess.TimeoutExpired):
        return ""
    return result.stdout.strip() if result.returncode == 0 else ""
