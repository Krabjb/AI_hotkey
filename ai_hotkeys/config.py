from __future__ import annotations

from dataclasses import dataclass, field, fields
import json
import os
from pathlib import Path
import shutil
import tempfile
import time

try:
    import tomllib
except ModuleNotFoundError:  # pragma: no cover - Python 3.10 fallback
    tomllib = None


APP_DIR_NAME = "ai-hotkeys"
PROJECT_ROOT = Path(__file__).resolve().parent.parent
BUILTIN_PROMPTS_DIR = PROJECT_ROOT / "prompts"
DEFAULT_TERMINAL_APP_IDS = (
    "konsole",
    "org.kde.konsole",
    "kitty",
    "alacritty",
    "wezterm",
    "gnome-terminal",
    "foot",
    "tilix",
)


def _xdg_config_home() -> Path:
    return Path(os.environ.get("XDG_CONFIG_HOME", Path.home() / ".config"))


USER_CONFIG_DIR = _xdg_config_home() / APP_DIR_NAME
USER_CONFIG_PATH = USER_CONFIG_DIR / "config.toml"
USER_PROMPTS_DIR = USER_CONFIG_DIR / "prompts"


@dataclass(frozen=True)
class TranslateConfig:
    url: str = "https://translate.google.com/"
    source_language: str = "auto"
    target_language: str = "en"
    max_chars: int = 5000


@dataclass(frozen=True)
class Config:
    browser_command: str = "google-chrome"
    chatgpt_url: str = "https://chatgpt.com/"
    open_new_tab: bool = True
    auto_copy: bool = True
    auto_paste: bool = True
    auto_send: bool = False
    copy_delay_ms: int = 300
    browser_open_delay_ms: int = 2200
    paste_delay_ms: int = 300
    notifications_enabled: bool = True
    notifications_verbose: bool = False
    large_text_warning_enabled: bool = True
    max_chars: int = 12000
    duplicate_action_window_ms: int = 900
    terminal_app_ids: tuple[str, ...] = DEFAULT_TERMINAL_APP_IDS
    translate: TranslateConfig = field(default_factory=TranslateConfig)
    explain_enabled: bool = True
    translate_enabled: bool = True
    rewrite_enabled: bool = True
    error_enabled: bool = True
    ask_enabled: bool = True

    def action_enabled(self, action: str) -> bool:
        return bool(getattr(self, f"{action}_enabled", True))


def load_config(path: Path = USER_CONFIG_PATH) -> Config:
    data = _read_toml(path) if path.exists() else {}
    defaults = Config()
    translate_data = data.get("translate", {})
    if not isinstance(translate_data, dict):
        translate_data = {}

    return Config(
        browser_command=_coerce_str(data.get("browser_command", defaults.browser_command)),
        chatgpt_url=_coerce_str(data.get("chatgpt_url", defaults.chatgpt_url)),
        open_new_tab=_coerce_bool(data.get("open_new_tab", defaults.open_new_tab)),
        auto_copy=_coerce_bool(data.get("auto_copy", defaults.auto_copy)),
        auto_paste=_coerce_bool(data.get("auto_paste", defaults.auto_paste)),
        # v2 never sends Enter, even if an old config says otherwise.
        auto_send=False,
        copy_delay_ms=_coerce_int(
            data.get("copy_delay_ms", defaults.copy_delay_ms), defaults.copy_delay_ms
        ),
        browser_open_delay_ms=_coerce_int(
            data.get("browser_open_delay_ms", defaults.browser_open_delay_ms),
            defaults.browser_open_delay_ms,
            allow_zero=True,
        ),
        paste_delay_ms=_coerce_int(
            data.get("paste_delay_ms", defaults.paste_delay_ms),
            defaults.paste_delay_ms,
            allow_zero=True,
        ),
        notifications_enabled=_coerce_bool(
            data.get("notifications_enabled", defaults.notifications_enabled)
        ),
        notifications_verbose=_coerce_bool(
            data.get("notifications_verbose", defaults.notifications_verbose)
        ),
        large_text_warning_enabled=_coerce_bool(
            data.get("large_text_warning_enabled", defaults.large_text_warning_enabled)
        ),
        max_chars=_coerce_int(data.get("max_chars", defaults.max_chars), defaults.max_chars),
        duplicate_action_window_ms=_coerce_int(
            data.get("duplicate_action_window_ms", defaults.duplicate_action_window_ms),
            defaults.duplicate_action_window_ms,
            allow_zero=True,
        ),
        terminal_app_ids=_coerce_string_tuple(
            data.get("terminal_app_ids", defaults.terminal_app_ids),
            defaults.terminal_app_ids,
        ),
        translate=TranslateConfig(
            url=_coerce_str(translate_data.get("url", defaults.translate.url)),
            source_language=_coerce_str(
                translate_data.get("source_language", defaults.translate.source_language)
            ),
            target_language=_coerce_str(
                translate_data.get("target_language", defaults.translate.target_language)
            ),
            max_chars=_coerce_int(
                translate_data.get("max_chars", defaults.translate.max_chars),
                defaults.translate.max_chars,
            ),
        ),
        explain_enabled=_coerce_bool(data.get("explain_enabled", True)),
        translate_enabled=_coerce_bool(data.get("translate_enabled", True)),
        rewrite_enabled=_coerce_bool(data.get("rewrite_enabled", True)),
        error_enabled=_coerce_bool(data.get("error_enabled", True)),
        ask_enabled=_coerce_bool(data.get("ask_enabled", True)),
    )


def save_config(config: Config, path: Path = USER_CONFIG_PATH) -> None:
    """Atomically save the complete v2 config."""
    path.parent.mkdir(parents=True, exist_ok=True)
    content = _serialize_toml(config)

    fd, temp_name = tempfile.mkstemp(prefix=f".{path.name}.", dir=path.parent)
    temp_path = Path(temp_name)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as config_file:
            config_file.write(content)
            config_file.flush()
            os.fsync(config_file.fileno())
        os.chmod(temp_path, 0o600)
        os.replace(temp_path, path)
    finally:
        temp_path.unlink(missing_ok=True)


def migrate_config(path: Path = USER_CONFIG_PATH) -> Path | None:
    """Add missing 2.1 keys while preserving existing TOML text and unknown values."""
    if not path.exists():
        save_config(Config(), path)
        return None

    data = _read_toml(path)
    lines = path.read_text(encoding="utf-8").splitlines()
    additions: list[str] = []
    if "duplicate_action_window_ms" not in data:
        additions.append("duplicate_action_window_ms = 900")
    if "notifications_verbose" not in data:
        additions.append("notifications_verbose = false")

    if additions:
        first_section = next(
            (index for index, line in enumerate(lines) if line.strip().startswith("[")),
            len(lines),
        )
        prefix = ([""] if first_section and lines[first_section - 1].strip() else []) + additions
        lines[first_section:first_section] = prefix + [""]

    translate = data.get("translate")
    defaults = TranslateConfig()
    translate_values = {
        "url": defaults.url,
        "source_language": defaults.source_language,
        "target_language": defaults.target_language,
        "max_chars": defaults.max_chars,
    }
    if not isinstance(translate, dict):
        if lines and lines[-1].strip():
            lines.append("")
        lines.append("[translate]")
        lines.extend(_render_migration_value(name, value) for name, value in translate_values.items())
    else:
        missing = [(name, value) for name, value in translate_values.items() if name not in translate]
        if missing:
            section_start = next(
                index
                for index, line in enumerate(lines)
                if line.strip().casefold() == "[translate]"
            )
            section_end = next(
                (
                    index
                    for index in range(section_start + 1, len(lines))
                    if lines[index].strip().startswith("[")
                ),
                len(lines),
            )
            lines[section_end:section_end] = [
                _render_migration_value(name, value) for name, value in missing
            ]

    changed = bool(additions) or not isinstance(translate, dict) or bool(
        isinstance(translate, dict)
        and any(name not in translate for name in translate_values)
    )
    if not changed:
        return None

    backup = path.with_name(f"{path.name}.backup-{time.strftime('%Y%m%d-%H%M%S')}")
    shutil.copy2(path, backup)
    _atomic_write_text(path, "\n".join(lines).rstrip() + "\n")
    return backup


def _serialize_toml(config: Config) -> str:
    lines: list[str] = []
    section_breaks = {
        "auto_copy",
        "copy_delay_ms",
        "notifications_enabled",
        "large_text_warning_enabled",
        "terminal_app_ids",
        "explain_enabled",
    }

    for field in fields(config):
        name = field.name
        if name == "translate":
            continue
        if name in section_breaks and lines and lines[-1] != "":
            lines.append("")
        value = getattr(config, name)
        if isinstance(value, bool):
            rendered = "true" if value else "false"
            lines.append(f"{name} = {rendered}")
        elif isinstance(value, int):
            lines.append(f"{name} = {value}")
        elif isinstance(value, tuple):
            lines.append(f"{name} = [")
            lines.extend(f"  {json.dumps(item, ensure_ascii=False)}," for item in value)
            lines.append("]")
        else:
            lines.append(f"{name} = {json.dumps(str(value), ensure_ascii=False)}")

    lines.extend(("", "[translate]"))
    for translate_field in fields(config.translate):
        name = translate_field.name
        value = getattr(config.translate, name)
        if isinstance(value, int):
            lines.append(f"{name} = {value}")
        else:
            lines.append(f"{name} = {json.dumps(str(value), ensure_ascii=False)}")

    return "\n".join(lines).rstrip() + "\n"


def _atomic_write_text(path: Path, content: str) -> None:
    fd, temp_name = tempfile.mkstemp(prefix=f".{path.name}.", dir=path.parent)
    temp_path = Path(temp_name)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as config_file:
            config_file.write(content)
            config_file.flush()
            os.fsync(config_file.fileno())
        os.chmod(temp_path, 0o600)
        os.replace(temp_path, path)
    finally:
        temp_path.unlink(missing_ok=True)


def _render_migration_value(name: str, value: object) -> str:
    if isinstance(value, int):
        return f"{name} = {value}"
    return f"{name} = {json.dumps(str(value), ensure_ascii=False)}"


def _read_toml(path: Path) -> dict[str, object]:
    if tomllib is None:  # pragma: no cover - Fedora target ships tomllib
        raise RuntimeError("Python 3.11 or newer is required to read config.toml")
    with path.open("rb") as config_file:
        parsed = tomllib.load(config_file)
    return parsed if isinstance(parsed, dict) else {}


def _coerce_str(value: object) -> str:
    return str(value).strip()


def _coerce_int(value: object, default: int, *, allow_zero: bool = False) -> int:
    try:
        number = int(value)
    except (TypeError, ValueError):
        return default
    minimum = 0 if allow_zero else 1
    return number if number >= minimum else default


def _coerce_bool(value: object) -> bool:
    if isinstance(value, bool):
        return value
    if isinstance(value, str):
        return value.strip().lower() in {"1", "true", "yes", "y", "on"}
    return bool(value)


def _coerce_string_tuple(value: object, default: tuple[str, ...]) -> tuple[str, ...]:
    if not isinstance(value, (list, tuple)):
        return default
    cleaned = tuple(str(item).strip() for item in value if str(item).strip())
    return cleaned or default
