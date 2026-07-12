from __future__ import annotations

import shlex
import subprocess
import time

from .clipboard import ClipboardError, write_text
from .config import Config
from .input_backend import ydotool_env, ydotool_ready
from .runtime import WAYLAND, X11, session_type, tool_path


class BrowserError(RuntimeError):
    """Raised when a URL cannot be opened in the configured browser."""


def open_url(config: Config, url: str) -> None:
    command = shlex.split(config.browser_command)
    if not command:
        raise BrowserError("browser_command is empty in config.toml")
    if config.open_new_tab:
        command.append("--new-tab")
    command.append(url)
    try:
        subprocess.Popen(
            command,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            start_new_session=True,
        )
    except OSError as exc:
        raise BrowserError(f"Could not open browser: {exc}") from exc


def open_chatgpt(config: Config) -> None:
    open_url(config, config.chatgpt_url)


def paste_prompt(config: Config, prompt: str) -> bool:
    """Best-effort paste. This function never emits an Enter key."""
    time.sleep(config.browser_open_delay_ms / 1000)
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


def _paste_commands() -> list[list[str]]:
    current = session_type()
    if current == WAYLAND and ydotool_ready():
        return [["ydotool", "key", "29:1", "47:1", "47:0", "29:0"]]
    if current == X11 and tool_path("xdotool"):
        return [["xdotool", "key", "--clearmodifiers", "ctrl+v"]]
    return []
