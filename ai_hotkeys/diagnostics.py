from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
import subprocess

from .clipboard import (
    ClipboardError,
    clipboard_backend,
    read_primary_text,
    read_text,
    selection_backend,
)
from .config import USER_CONFIG_PATH
from .input_backend import selected_input_backend, ydotool_status
from .runtime import WAYLAND, session_type, tool_path
from .session_cache import cache_path, text_hash


TOOLS = ("google-chrome", "wl-paste", "wl-copy", "xclip", "xdotool", "ydotool", "ydotoold", "kdotool")


@dataclass(frozen=True)
class TextProbe:
    available: bool
    length: int = 0
    digest: str = ""


def tool_status() -> dict[str, bool]:
    return {tool: bool(tool_path(tool)) for tool in TOOLS}


def probe_clipboard(*, primary: bool = False) -> TextProbe:
    try:
        text = read_primary_text() if primary else read_text()
    except ClipboardError:
        return TextProbe(False)
    return TextProbe(True, len(text), text_hash(text)[:12] if text else "")


def diagnostic_report(config_path: Path = USER_CONFIG_PATH) -> str:
    current = session_type()
    tools = tool_status()
    ydotool = ydotool_status()
    clipboard = probe_clipboard()
    primary = probe_clipboard(primary=True)
    xdotool_label = "missing"
    if tools["xdotool"]:
        xdotool_label = "installed, disabled on Wayland" if current == WAYLAND else "found"

    lines = [
        "AI Hotkeys 2.1 diagnostics",
        f"session: {current}",
        f"clipboard_backend: {clipboard_backend()}",
        f"selection_backend: {selection_backend()}",
        f"input_backend: {selected_input_backend()}",
        f"config: {config_path}",
        f"session_cache: {cache_path()}",
        f"google-chrome: {'found' if tools['google-chrome'] else 'missing'}",
        f"wl-copy: {'found' if tools['wl-copy'] else 'missing'}",
        f"wl-paste: {'found' if tools['wl-paste'] else 'missing'}",
        f"xclip: {'found' if tools['xclip'] else 'missing'}",
        f"kdotool: {'found' if tools['kdotool'] else 'missing'}",
        f"ydotool: {'found' if ydotool.client_found else 'missing'}",
        f"ydotoold: {'found' if ydotool.daemon_found else 'missing'}",
        f"ydotoold_state: {_ydotool_service_status()}",
        f"ydotool_socket: {ydotool.socket_path or 'missing'}",
        f"ydotool_ready: {'yes' if ydotool.ready else 'no'} ({ydotool.reason})",
        f"xdotool: {xdotool_label}",
        _format_probe("clipboard", clipboard),
        _format_probe("primary_selection", primary),
    ]
    return "\n".join(lines)


def _format_probe(name: str, probe: TextProbe) -> str:
    if not probe.available:
        return f"{name}: unavailable"
    state = "non-empty" if probe.length else "empty"
    return f"{name}: {state}, length={probe.length}, sha256={probe.digest or 'empty'}"


def _ydotool_service_status() -> str:
    if not tool_path("systemctl"):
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
