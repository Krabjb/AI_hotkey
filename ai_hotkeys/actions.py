from __future__ import annotations

from . import __app_name__
from .browser import BrowserError, open_chatgpt, paste_prompt
from .clipboard import ClipboardError, write_text
from .config import Config
from .dialogs import confirm_large_text
from .notifications import error, notify
from .google_translate import open_translate
from .prompts import PromptError, render_prompt
from .selection import SelectedText, acquire_text
from .session_cache import save_generated


PROMPT_ACTIONS = {"explain", "rewrite", "error"}
TEXT_ACTIONS = PROMPT_ACTIONS | {"ask", "translate"}


def run_action(action: str, config: Config) -> int:
    if action == "open":
        return _open_only(config)
    if action not in TEXT_ACTIONS:
        error(f"{__app_name__}: unknown action", action)
        return 2
    if not config.action_enabled(action):
        notify(
            "AI Hotkeys: действие отключено",
            action,
            enabled=config.notifications_enabled,
        )
        return 0
    if action == "ask":
        return _run_ask(config)
    if action == "translate":
        return _run_translate(config)
    return _run_prompt_action(action, config)


def _run_prompt_action(action: str, config: Config) -> int:
    selected = acquire_text(config)
    if selected is None:
        notify(
            "AI Hotkeys: текст не найден",
            "Выделите или скопируйте текст и повторите действие.",
            enabled=config.notifications_enabled,
        )
        return 1
    if not _allow_text(selected, config):
        return 0
    _notify_copy_fallback(selected, config)

    try:
        prompt = render_prompt(action, selected.text)
    except PromptError as exc:
        error("AI Hotkeys: ошибка шаблона", str(exc))
        return 1
    return _deliver_text(prompt, config)


def _run_ask(config: Config) -> int:
    # Ask deliberately ignores ordinary clipboard and session cache. Without a
    # current selection it opens an empty ChatGPT tab.
    selected = acquire_text(config, fresh_only=True)
    if selected is None:
        return _open_only(config)
    if not _allow_text(selected, config):
        return 0
    return _deliver_text(selected.text, config)


def _run_translate(config: Config) -> int:
    selected = acquire_text(config, fresh_only=True)
    try:
        if selected is None:
            open_translate(config)
            return 0
        if len(selected.text) > config.translate.max_chars:
            write_text(selected.text)
            open_translate(config)
            notify(
                "Текст слишком длинный. Он скопирован — вставьте его через Ctrl+V.",
                enabled=config.notifications_enabled,
            )
            return 0
        open_translate(config, selected.text)
        return 0
    except ClipboardError as exc:
        error("AI Hotkeys: ошибка буфера обмена", str(exc))
    except BrowserError as exc:
        error("AI Hotkeys: ошибка браузера", str(exc))
    return 1


def _allow_text(selected: SelectedText, config: Config) -> bool:
    if len(selected.text) <= config.max_chars or not config.large_text_warning_enabled:
        return True
    notify(
        "AI Hotkeys: большой текст",
        enabled=config.notifications_enabled,
    )
    return confirm_large_text(len(selected.text), config.max_chars)


def _deliver_text(text: str, config: Config) -> int:
    try:
        write_text(text)
    except ClipboardError as exc:
        error("AI Hotkeys: ошибка буфера обмена", str(exc))
        return 1

    try:
        save_generated(text)
    except OSError:
        pass
    try:
        open_chatgpt(config)
    except BrowserError as exc:
        notify(
            "AI Hotkeys: промпт скопирован",
            "Не удалось автоматически открыть ChatGPT.",
            enabled=config.notifications_enabled,
        )
        error("AI Hotkeys: ошибка браузера", str(exc))
        return 1

    if config.auto_paste and paste_prompt(config, text):
        notify(
            "AI Hotkeys: ChatGPT открыт",
            "Текст вставлен. Нажмите Enter, когда будете готовы.",
            enabled=config.notifications_enabled,
        )
    else:
        notify(
            "Текст скопирован. Нажмите Ctrl+V в ChatGPT.",
            enabled=config.notifications_enabled,
        )
    return 0


def _open_only(config: Config) -> int:
    try:
        open_chatgpt(config)
    except BrowserError as exc:
        error("AI Hotkeys: ошибка браузера", str(exc))
        return 1
    notify("AI Hotkeys: ChatGPT открыт", enabled=config.notifications_enabled)
    return 0


def _notify_copy_fallback(selected: SelectedText, config: Config) -> None:
    if not selected.fallback_used:
        return
    body = selected.fallback_reason if config.notifications_verbose else ""
    notify(
        "Не удалось автоматически скопировать выделение. Использован буфер обмена.",
        body,
        enabled=config.notifications_enabled,
    )
