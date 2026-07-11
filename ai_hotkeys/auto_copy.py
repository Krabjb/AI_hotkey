from __future__ import annotations

from dataclasses import dataclass
import os
import shutil
import subprocess
import time

from .active_window import get_active_window, is_terminal
from .clipboard import ClipboardError, read_text
from .config import Config
from .input_backend import ydotool_env, ydotool_ready


@dataclass(frozen=True)
class AutoCopyResult:
    text: str = ""
    attempted: bool = False
    terminal: bool = False
    backend: str = ""
    reason: str = ""


def copy_selected_text(config: Config) -> AutoCopyResult:
    window = get_active_window()
    if window is None:
        return AutoCopyResult(reason="active application could not be identified")

    terminal = is_terminal(window, config.terminal_app_ids)
    command, backend = _copy_command(terminal, window.backend)
    if not command:
        return AutoCopyResult(
            terminal=terminal,
            reason="no safe keyboard automation backend is available",
        )

    try:
        result = subprocess.run(
            command,
            check=False,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            timeout=3,
            env=ydotool_env() if command[0] == "ydotool" else None,
        )
    except (OSError, subprocess.TimeoutExpired):
        return AutoCopyResult(attempted=True, terminal=terminal, backend=backend, reason="copy failed")

    if result.returncode != 0:
        return AutoCopyResult(attempted=True, terminal=terminal, backend=backend, reason="copy failed")

    time.sleep(config.copy_delay_ms / 1000)
    try:
        text = read_text()
    except ClipboardError:
        text = ""
    return AutoCopyResult(
        text=text,
        attempted=True,
        terminal=terminal,
        backend=backend,
        reason="" if text.strip() else "copy produced no text",
    )


def _copy_command(terminal: bool, window_backend: str) -> tuple[list[str], str]:
    wayland = bool(os.environ.get("WAYLAND_DISPLAY"))
    x11 = bool(os.environ.get("DISPLAY"))

    if wayland and window_backend == "kdotool" and ydotool_ready():
        if terminal:
            keys = ["29:1", "42:1", "46:1", "46:0", "42:0", "29:0"]
        else:
            keys = ["29:1", "46:1", "46:0", "29:0"]
        return ["ydotool", "key", *keys], "ydotool"

    # xdotool is safe here only for an active window it was able to identify.
    if x11 and window_backend == "xdotool" and shutil.which("xdotool"):
        shortcut = "ctrl+shift+c" if terminal else "ctrl+c"
        return ["xdotool", "key", "--clearmodifiers", shortcut], "xdotool"

    return [], ""
