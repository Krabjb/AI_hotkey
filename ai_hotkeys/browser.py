from __future__ import annotations

import os
import shlex
import shutil
import subprocess
import time

from .active_window import get_active_window
from .clipboard import ClipboardError, write_text
from .config import Config
from .input_backend import ydotool_env, ydotool_ready


class BrowserError(RuntimeError):
    """Raised when ChatGPT cannot be opened."""


def open_chatgpt(config: Config) -> None:
    command = shlex.split(config.browser_command)
    if not command:
        raise BrowserError("browser_command is empty in config.toml")

    if config.open_new_tab:
        command.append("--new-tab")
    command.append(config.chatgpt_url)

    try:
        subprocess.Popen(
            command,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            start_new_session=True,
        )
    except OSError as exc:
        raise BrowserError(f"Could not open browser: {exc}") from exc


def paste_prompt(config: Config, prompt: str) -> bool:
    """Best-effort paste. This function never emits an Enter key."""
    time.sleep(config.browser_open_delay_ms / 1000)

    # Chrome can replace the current clipboard owner while opening. Reassert the
    # exact prompt immediately before the paste attempt.
    try:
        write_text(prompt)
    except ClipboardError:
        return False

    time.sleep(config.paste_delay_ms / 1000)
    for command in _paste_commands():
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
            continue
        if result.returncode == 0:
            return True
    return False


def paste_backend() -> str:
    commands = _paste_commands()
    return commands[0][0] if commands else "unavailable"


def _paste_commands() -> list[list[str]]:
    wayland = bool(os.environ.get("WAYLAND_DISPLAY"))
    x11 = bool(os.environ.get("DISPLAY"))
    commands: list[list[str]] = []

    if wayland and ydotool_ready():
        commands.append(["ydotool", "key", "29:1", "47:1", "47:0", "29:0"])

    if x11 and shutil.which("xdotool"):
        if not wayland:
            commands.append(["xdotool", "key", "--clearmodifiers", "ctrl+v"])
        else:
            # In a Wayland session xdotool is valid only when the focused Chrome
            # window is actually an XWayland window visible to xdotool.
            window = get_active_window()
            identity = f"{window.app_id} {window.title}".casefold() if window else ""
            if window and window.backend == "xdotool" and any(
                name in identity for name in ("chrome", "chromium")
            ):
                commands.append(["xdotool", "key", "--clearmodifiers", "ctrl+v"])

    return commands
