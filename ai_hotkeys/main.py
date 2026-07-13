from __future__ import annotations

import argparse
from pathlib import Path
import sys
import time

if __package__ in {None, ""}:  # Support direct execution: python ai_hotkeys/main.py
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from ai_hotkeys import __app_name__, __version__
from ai_hotkeys.actions import run_action
from ai_hotkeys.config import Config, USER_CONFIG_PATH, load_config
from ai_hotkeys.debounce import is_duplicate_action
from ai_hotkeys.diagnostics import diagnostic_report
from ai_hotkeys.notifications import error


COMMANDS = (
    "explain",
    "translate",
    "rewrite",
    "error",
    "ask",
    "open",
    "menu",
    "settings",
    "doctor",
)
DEBOUNCED_COMMANDS = set(COMMANDS) - {"doctor"}


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="ai-hotkeys",
        description=(
            "Use selected text with ChatGPT or Google Translate without an API or automatic Enter."
        ),
    )
    parser.add_argument("command", choices=COMMANDS, help="Action to run.")
    parser.add_argument(
        "--version",
        action="version",
        version=f"{__app_name__} {__version__}",
    )
    parser.add_argument(
        "--config",
        type=Path,
        default=USER_CONFIG_PATH,
        help=f"Path to config.toml. Default: {USER_CONFIG_PATH}",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    try:
        config = load_config(args.config)
    except (OSError, RuntimeError, ValueError) as exc:
        error("AI Hotkeys: config error", str(exc))
        return 1

    if args.command in DEBOUNCED_COMMANDS and is_duplicate_action(
        args.command, config.duplicate_action_window_ms
    ):
        return 0

    if args.command == "doctor":
        print(diagnostic_report(args.config))
        return 0
    if args.command == "menu":
        return _run_menu(config, args.config)
    if args.command == "settings":
        return _run_settings(config, args.config)
    return run_action(args.command, config)


def _run_menu(config: Config, config_path: Path) -> int:
    try:
        from ai_hotkeys.gui.action_menu import show_action_menu
    except ImportError:
        error("AI Hotkeys: PySide6 не найден", "Запустите ./install.sh")
        return 1
    selected = show_action_menu(config)
    if not selected:
        return 0
    if selected == "settings":
        return _run_settings(config, config_path)
    time.sleep(0.15)
    return run_action(selected, config)


def _run_settings(config: Config, path: Path) -> int:
    try:
        from ai_hotkeys.gui.settings_window import show_settings
    except ImportError:
        error("AI Hotkeys: PySide6 не найден", "Запустите ./install.sh")
        return 1
    return show_settings(config, path)


if __name__ == "__main__":
    raise SystemExit(main())
