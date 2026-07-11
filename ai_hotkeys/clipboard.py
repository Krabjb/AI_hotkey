from __future__ import annotations

from collections.abc import Iterable
import os
import shutil
import subprocess


class ClipboardError(RuntimeError):
    """Raised when clipboard tools are unavailable or fail."""


def read_text() -> str:
    return _read_selection(primary=False)


def read_primary_text() -> str:
    return _read_selection(primary=True)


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

        # Empty clipboard or non-text clipboard data should behave like empty text.
        if command[0] in {"wl-paste", "xclip"} and result.returncode == 1:
            return ""

        errors.append(_format_error(command, result))

    if not errors:
        raise ClipboardError("No clipboard tool found. Install wl-clipboard or xclip.")

    selection_name = "primary selection" if primary else "clipboard"
    raise ClipboardError(
        f"Could not read {selection_name}. Install wl-clipboard for Wayland or xclip for X11."
    )


def write_text(text: str) -> None:
    errors: list[str] = []

    for command in _write_commands():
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
            # Clipboard owners such as xclip intentionally stay alive to serve
            # paste requests. Once stdin is consumed, that means the copy worked.
            if process.stdin is not None:
                process.stdin.close()
            return
        except OSError as exc:
            errors.append(f"{command[0]} failed: {exc}")
            continue

        if process.returncode == 0:
            return

        detail = (stderr or "").strip()
        if detail:
            errors.append(f"{command[0]} exited with {process.returncode}: {detail}")
        else:
            errors.append(f"{command[0]} exited with {process.returncode}")

    if not errors:
        raise ClipboardError("No clipboard tool found. Install wl-clipboard or xclip.")

    raise ClipboardError("Could not write prompt to clipboard: " + "; ".join(errors))


def _read_commands(*, primary: bool = False) -> Iterable[list[str]]:
    wayland = bool(os.environ.get("WAYLAND_DISPLAY"))
    x11 = bool(os.environ.get("DISPLAY"))
    wl_command = ["wl-paste"]
    if primary:
        wl_command.append("--primary")
    wl_command.extend(["--type", "text", "--no-newline"])
    xclip_selection = "primary" if primary else "clipboard"

    if wayland and shutil.which("wl-paste"):
        yield wl_command
    if x11 and shutil.which("xclip"):
        yield ["xclip", "-selection", xclip_selection, "-out"]
    if not wayland and shutil.which("wl-paste"):
        yield wl_command
    if not x11 and shutil.which("xclip"):
        yield ["xclip", "-selection", xclip_selection, "-out"]


def _write_commands() -> Iterable[list[str]]:
    wayland = bool(os.environ.get("WAYLAND_DISPLAY"))
    x11 = bool(os.environ.get("DISPLAY"))

    if wayland and shutil.which("wl-copy"):
        yield ["wl-copy"]
    if x11 and shutil.which("xclip"):
        yield ["xclip", "-selection", "clipboard", "-in"]
    if not wayland and shutil.which("wl-copy"):
        yield ["wl-copy"]
    if not x11 and shutil.which("xclip"):
        yield ["xclip", "-selection", "clipboard", "-in"]


def _format_error(command: list[str], result: subprocess.CompletedProcess[str]) -> str:
    stderr = (result.stderr or "").strip()
    if stderr:
        return f"{command[0]} exited with {result.returncode}: {stderr}"
    return f"{command[0]} exited with {result.returncode}"
