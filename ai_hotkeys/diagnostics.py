from __future__ import annotations

from dataclasses import dataclass
import os
from pathlib import Path
import shutil
import subprocess

from .browser import paste_backend
from .clipboard import ClipboardError, read_primary_text, read_text
from .config import USER_CONFIG_PATH
from .session_cache import cache_path, text_hash
from .input_backend import ydotool_ready, ydotool_socket


TOOLS = ("google-chrome", "wl-paste", "wl-copy", "xclip", "xdotool", "ydotool", "kdotool")


@dataclass(frozen=True)
class TextProbe:
    available: bool
    length: int = 0
    digest: str = ""


def session_type() -> str:
    declared = os.environ.get("XDG_SESSION_TYPE", "").strip().lower()
    if declared:
        return declared
    if os.environ.get("WAYLAND_DISPLAY"):
        return "wayland"
    if os.environ.get("DISPLAY"):
        return "x11"
    return "unknown"


def tool_status() -> dict[str, bool]:
    return {tool: bool(shutil.which(tool)) for tool in TOOLS}


def probe_clipboard(*, primary: bool = False) -> TextProbe:
    try:
        text = read_primary_text() if primary else read_text()
    except ClipboardError:
        return TextProbe(False)
    return TextProbe(True, len(text), text_hash(text)[:12] if text else "")


def diagnostic_report(config_path: Path = USER_CONFIG_PATH) -> str:
    tools = tool_status()
    clipboard = probe_clipboard()
    primary = probe_clipboard(primary=True)
    lines = [
        "AI Hotkeys 2 diagnostics",
        f"session: {session_type()}",
        f"config: {config_path}",
        f"session_cache: {cache_path()}",
        f"paste_backend: {paste_backend()}",
        f"ydotool_service: {_ydotool_service_status()}",
        f"ydotool_socket: {ydotool_socket() or 'unavailable'}",
        f"ydotool_ready: {'yes' if ydotool_ready() else 'no'}",
    ]
    lines.extend(f"{name}: {'found' if found else 'missing'}" for name, found in tools.items())
    lines.extend(
        [
            _format_probe("clipboard", clipboard),
            _format_probe("primary_selection", primary),
        ]
    )
    return "\n".join(lines)


def _format_probe(name: str, probe: TextProbe) -> str:
    if not probe.available:
        return f"{name}: unavailable"
    digest = probe.digest or "empty"
    return f"{name}: available, length={probe.length}, sha256={digest}"


def _ydotool_service_status() -> str:
    if not shutil.which("systemctl"):
        return "unknown"
    try:
        result = subprocess.run(
            ["systemctl", "is-active", "ydotool.service"],
            check=False,
            capture_output=True,
            text=True,
            timeout=2,
        )
    except (OSError, subprocess.TimeoutExpired):
        return "unknown"
    return result.stdout.strip() or "inactive"
