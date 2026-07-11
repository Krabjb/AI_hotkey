from __future__ import annotations

from pathlib import Path

from .config import BUILTIN_PROMPTS_DIR, USER_PROMPTS_DIR


class PromptError(RuntimeError):
    """Raised when a prompt template cannot be found."""


def render_prompt(action: str, text: str) -> str:
    template = load_template(action)
    if "{{text}}" not in template:
        template = template.rstrip() + "\n\n{{text}}\n"
    return template.replace("{{text}}", text)


def load_template(action: str) -> str:
    filename = f"{action}.txt"

    for directory in (USER_PROMPTS_DIR, BUILTIN_PROMPTS_DIR):
        path = directory / filename
        if path.exists():
            return path.read_text(encoding="utf-8")

    raise PromptError(f"Prompt template not found: {filename}")


def built_in_prompt_files() -> list[Path]:
    return sorted(BUILTIN_PROMPTS_DIR.glob("*.txt"))

