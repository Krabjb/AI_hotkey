from __future__ import annotations

import os
from pathlib import Path
import shutil


def ydotool_socket() -> Path | None:
    candidates: list[Path] = []
    configured = os.environ.get("YDOTOOL_SOCKET")
    runtime = os.environ.get("XDG_RUNTIME_DIR")
    if configured:
        candidates.append(Path(configured))
    candidates.extend((Path("/run/ydotool/socket"), Path("/tmp/.ydotool_socket")))
    if runtime:
        candidates.extend(
            (Path(runtime) / ".ydotool_socket", Path(runtime) / "ydotool" / "socket")
        )
    return next((path for path in candidates if path.exists() and os.access(path, os.W_OK)), None)


def ydotool_ready() -> bool:
    return bool(shutil.which("ydotool") and ydotool_socket())


def ydotool_env() -> dict[str, str]:
    environment = os.environ.copy()
    socket = ydotool_socket()
    if socket is not None:
        environment["YDOTOOL_SOCKET"] = str(socket)
    return environment
