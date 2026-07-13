from __future__ import annotations

from dataclasses import dataclass
from functools import lru_cache
import os
from pathlib import Path
import socket
import stat

from .runtime import WAYLAND, X11, session_type, tool_path


@dataclass(frozen=True)
class YdotoolStatus:
    ready: bool
    client_found: bool
    daemon_found: bool
    socket_path: Path | None
    socket_reachable: bool
    reason: str


def _socket_candidates() -> tuple[Path, ...]:
    paths: list[Path] = []
    configured = os.environ.get("YDOTOOL_SOCKET")
    runtime = os.environ.get("XDG_RUNTIME_DIR")
    if configured:
        paths.append(Path(configured))
    paths.extend((Path("/run/ydotool/socket"), Path("/tmp/.ydotool_socket")))
    if runtime:
        paths.extend(
            (Path(runtime) / ".ydotool_socket", Path(runtime) / "ydotool" / "socket")
        )
    return tuple(dict.fromkeys(paths))


@lru_cache(maxsize=1)
def ydotool_status() -> YdotoolStatus:
    client_found = bool(tool_path("ydotool"))
    daemon_found = bool(tool_path("ydotoold"))
    if not client_found:
        return YdotoolStatus(False, False, daemon_found, None, False, "ydotool is missing")
    if not daemon_found:
        return YdotoolStatus(False, True, False, None, False, "ydotoold is missing")

    existing: Path | None = None
    writable: Path | None = None
    for path in _socket_candidates():
        try:
            mode = path.stat().st_mode
        except OSError:
            continue
        if stat.S_ISSOCK(mode):
            existing = existing or path
            if not os.access(path, os.W_OK):
                continue
            writable = writable or path
            if _can_connect(path):
                return YdotoolStatus(True, True, True, path, True, "ready")

    if existing is None:
        reason = "socket is missing"
    elif writable is None:
        reason = "socket is not writable"
    else:
        reason = "socket is stale or daemon is unreachable"
    return YdotoolStatus(False, True, True, writable or existing, False, reason)


def ydotool_ready() -> bool:
    return ydotool_status().ready


def ydotool_socket() -> Path | None:
    status = ydotool_status()
    return status.socket_path if status.ready else None


def ydotool_env() -> dict[str, str]:
    environment = os.environ.copy()
    socket_path = ydotool_socket()
    if socket_path is not None:
        environment["YDOTOOL_SOCKET"] = str(socket_path)
    return environment


def selected_input_backend() -> str:
    current = session_type()
    if current == WAYLAND:
        return "ydotool" if ydotool_ready() else "unavailable"
    if current == X11:
        return "xdotool" if tool_path("xdotool") else "unavailable"
    return "unavailable"


def clear_input_cache() -> None:
    ydotool_status.cache_clear()


def _can_connect(path: Path) -> bool:
    for socket_type in (socket.SOCK_DGRAM, socket.SOCK_STREAM):
        client = socket.socket(socket.AF_UNIX, socket_type)
        client.settimeout(0.25)
        try:
            client.connect(str(path))
        except OSError:
            continue
        finally:
            client.close()
        return True
    return False
