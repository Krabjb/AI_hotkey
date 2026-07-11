from __future__ import annotations

import os
from pathlib import Path
import tempfile

from PySide6.QtWidgets import (
    QDialog,
    QDialogButtonBox,
    QLabel,
    QMessageBox,
    QPlainTextEdit,
    QVBoxLayout,
    QWidget,
)

from ..config import BUILTIN_PROMPTS_DIR, USER_PROMPTS_DIR
from ..prompts import load_template


class ActionEditor(QDialog):
    def __init__(self, action: str, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.action = action
        self.setWindowTitle(f"AI Hotkeys: {action}")
        self.resize(680, 480)

        layout = QVBoxLayout(self)
        layout.addWidget(QLabel("Шаблон промпта. Используйте {{text}} для исходного текста."))
        self.editor = QPlainTextEdit(load_template(action))
        self.editor.setTabChangesFocus(True)
        layout.addWidget(self.editor, 1)

        buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Save | QDialogButtonBox.StandardButton.Cancel
        )
        buttons.accepted.connect(self.save)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)

    def save(self) -> None:
        _atomic_write(USER_PROMPTS_DIR / f"{self.action}.txt", self.editor.toPlainText())
        self.accept()


def restore_default_prompt(action: str, parent: QWidget | None = None) -> bool:
    answer = QMessageBox.question(
        parent,
        "AI Hotkeys",
        f"Восстановить стандартный шаблон {action}?",
    )
    if answer != QMessageBox.StandardButton.Yes:
        return False
    source = BUILTIN_PROMPTS_DIR / f"{action}.txt"
    if not source.exists():
        return False
    _atomic_write(USER_PROMPTS_DIR / source.name, source.read_text(encoding="utf-8"))
    return True


def _atomic_write(path: Path, content: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, temp_name = tempfile.mkstemp(prefix=f".{path.name}.", dir=path.parent)
    temp_path = Path(temp_name)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as prompt_file:
            prompt_file.write(content)
            prompt_file.flush()
            os.fsync(prompt_file.fileno())
        os.replace(temp_path, path)
    finally:
        temp_path.unlink(missing_ok=True)
