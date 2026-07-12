from __future__ import annotations

from collections.abc import Iterable
import subprocess

from .runtime import UNKNOWN, WAYLAND, X11, session_type, tool_path


class ClipboardError(RuntimeError):
    """Raised when clipboard tools are unavailable or fail."""


def read_text() -> str:
    return _read_selection(primary=False)


def read_primary_text() -> str:
    return _read_selection(primary=True)


def clipboard_backend() -> str:
    current = session_type()
    if current == WAYLAND:
        return "wl-clipboard" if tool_path("wl-paste") and tool_path("wl-copy") else "unavailable"
    if current == X11:
        return "xclip" if tool_path("xclip") else "unavailable"
    return "wl-clipboard" if tool_path("wl-paste") and tool_path("wl-copy") else (
        "xclip" if tool_path("xclip") else "unavailable"
    )


def selection_backend() -> str:
    current = session_type()
    if current == WAYLAND:
        return "wl-paste --primary" if tool_path("wl-paste") else "unavailable"
    if current == X11:
        return "xclip primary" if tool_path("xclip") else "unavailable"
    return "wl-paste --primary" if tool_path("wl-paste") else (
        "xclip primary" if tool_path("xclip") else "unavailable"
    )


def _read_selection(*, primary: bool) -> str:
    errors: list[str] = []
    for command in _read_commands(primary=primary):
        try:
            result = subprocess.run(
                command,
                check=False,
                capture_output=True,
                text=True,
                timeout=5,
            )
        except (OSError, subprocess.TimeoutExpired) as exc:
            errors.append(f"{command[0]} failed: {exc}")
            continue
        if result.returncode == 0:
            return result.stdout
        if command[0] in {"wl-paste", "xclip"} and result.returncode == 1:
            return ""
        errors.append(_format_error(command, result))

    if not errors:
        raise ClipboardError("No clipboard tool found. Install wl-clipboard or xclip.")
    name = "primary selection" if primary else "clipboard"
    raise ClipboardError(f"Could not read {name}. Check the configured clipboard backend.")


def write_text(text: str) -> None:
    errors: list[str] = []
    for command in _write_commands():
        process: subprocess.Popen[str] | None = None
        try:
            process = subprocess.Popen(
                command,
                stdin=subprocess.PIPE,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.PIPE,
                text=True,
                start_new_session=True,
            )
            _, stderr = process.communicate(text, timeout=0.5)
        except subprocess.TimeoutExpired:
            if process is not None and process.stdin is not None and not process.stdin.closed:
                process.stdin.close()
            return
        except OSError as exc:
            errors.append(f"{command[0]} failed: {exc}")
            continue
        if process.returncode == 0:
            return
        detail = (stderr or "").strip()
        errors.append(
            f"{command[0]} exited with {process.returncode}"
            + (f": {detail}" if detail else "")
        )

    if not errors:
        raise ClipboardError("No clipboard tool found. Install wl-clipboard or xclip.")
    raise ClipboardError("Could not write text to clipboard: " + "; ".join(errors))


def _read_commands(*, primary: bool = False) -> Iterable[list[str]]:
    current = session_type()
    wl = ["wl-paste"] + (["--primary"] if primary else []) + ["--type", "text", "--no-newline"]
    xclip = ["xclip", "-selection", "primary" if primary else "clipboard", "-out"]

    if current == WAYLAND:
        if tool_path("wl-paste"):
            yield wl
        return
    if current == X11:
        if tool_path("xclip"):
            yield xclip
        return
    if current == UNKNOWN:
        if tool_path("wl-paste"):
            yield wl
        if tool_path("xclip"):
            yield xclip


def _write_commands() -> Iterable[list[str]]:
    current = session_type()
    if current == WAYLAND:
        if tool_path("wl-copy"):
            yield ["wl-copy"]
        return
    if current == X11:
        if tool_path("xclip"):
            yield ["xclip", "-selection", "clipboard", "-in"]
        return
    if tool_path("wl-copy"):
        yield ["wl-copy"]
    if tool_path("xclip"):
        yield ["xclip", "-selection", "clipboard", "-in"]


def _format_error(command: list[str], result: subprocess.CompletedProcess[str]) -> str:
    stderr = (result.stderr or "").strip()
    return f"{command[0]} exited with {result.returncode}" + (f": {stderr}" if stderr else "")
