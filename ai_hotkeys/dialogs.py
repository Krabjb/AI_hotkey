from __future__ import annotations

import shutil
import subprocess
import sys

from . import __app_name__


def notify(summary: str, body: str = "") -> None:
    if shutil.which("notify-send"):
        command = ["notify-send", "-a", __app_name__, summary]
        if body:
            command.append(body)
        _run_quiet(command)
        return

    if shutil.which("kdialog"):
        message = summary if not body else f"{summary}\n\n{body}"
        _run_quiet(["kdialog", "--title", __app_name__, "--passivepopup", message, "5"])
        return

    if sys.stderr.isatty():
        print(f"{summary}: {body}" if body else summary, file=sys.stderr)


def error(summary: str, body: str = "") -> None:
    if shutil.which("kdialog"):
        message = summary if not body else f"{summary}\n\n{body}"
        _run_quiet(["kdialog", "--title", __app_name__, "--error", message])
        return

    notify(summary, body)


def confirm_large_text(length: int, max_chars: int) -> bool:
    message = (
        f"Clipboard text is large: {length} characters.\n\n"
        f"The configured limit is {max_chars} characters.\n"
        "Continue and open ChatGPT anyway?"
    )

    if shutil.which("kdialog"):
        result = subprocess.run(
            ["kdialog", "--title", __app_name__, "--warningcontinuecancel", message],
            check=False,
        )
        return result.returncode == 0

    if sys.stdin.isatty():
        print(message, file=sys.stderr)
        answer = input("Continue? [y/N]: ").strip().lower()
        return answer in {"y", "yes", "д", "да"}

    notify(
        "AI Hotkeys: text is too large",
        "Cannot ask for confirmation without kdialog or a terminal. Action cancelled.",
    )
    return False


def _run_quiet(command: list[str]) -> None:
    try:
        subprocess.run(
            command,
            check=False,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            timeout=5,
        )
    except (OSError, subprocess.TimeoutExpired):
        return

