from __future__ import annotations

from functools import lru_cache
from os import environ
import shutil
from typing import Mapping


WAYLAND = "wayland"
X11 = "x11"
UNKNOWN = "unknown"


def session_type(environment: Mapping[str, str] | None = None) -> str:
    values = environment if environment is not None else environ
    declared = values.get("XDG_SESSION_TYPE", "").strip().lower()

    if declared == WAYLAND or values.get("WAYLAND_DISPLAY"):
        return WAYLAND
    if declared in {X11, "xorg"}:
        return X11
    return UNKNOWN


@lru_cache(maxsize=None)
def tool_path(name: str) -> str | None:
    return shutil.which(name)


def clear_runtime_caches() -> None:
    tool_path.cache_clear()
