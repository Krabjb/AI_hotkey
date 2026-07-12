from __future__ import annotations

from dataclasses import replace
from pathlib import Path
import subprocess
import sys
import time

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QApplication,
    QCheckBox,
    QFormLayout,
    QHBoxLayout,
    QHeaderView,
    QLineEdit,
    QMainWindow,
    QMessageBox,
    QPlainTextEdit,
    QPushButton,
    QSpinBox,
    QTabWidget,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)

from ..browser import BrowserError, open_chatgpt, paste_prompt
from ..clipboard import ClipboardError, read_text, write_text
from ..config import Config, TranslateConfig, save_config
from ..diagnostics import diagnostic_report, probe_clipboard
from ..session_cache import save_generated
from ..runtime import tool_path
from .action_editor import ActionEditor, restore_default_prompt


ACTION_ROWS = (
    ("explain", "Explain", "Alt+E"),
    ("translate", "Translate", "Alt+T"),
    ("rewrite", "Rewrite", "Alt+R"),
    ("error", "Error", "Alt+C"),
    ("ask", "Ask", "Alt+G"),
)
HOTKEY_ROWS = ACTION_ROWS + (("menu", "Menu", "Meta+Space"),)


class SettingsWindow(QMainWindow):
    def __init__(self, config: Config, config_path: Path) -> None:
        super().__init__()
        self.config = config
        self.config_path = config_path
        self.action_checks: dict[str, QCheckBox] = {}
        self._last_diagnostic_test_ms: dict[str, float] = {}
        self.setWindowTitle("AI Hotkeys Settings")
        self.resize(900, 680)

        root = QWidget()
        root_layout = QVBoxLayout(root)
        tabs = QTabWidget()
        tabs.addTab(self._general_tab(), "Основные")
        tabs.addTab(self._translate_tab(), "Google Translate")
        tabs.addTab(self._actions_tab(), "Действия")
        tabs.addTab(self._hotkeys_tab(), "Хоткеи")
        tabs.addTab(self._diagnostics_tab(), "Диагностика")
        root_layout.addWidget(tabs, 1)

        footer = QHBoxLayout()
        footer.addStretch(1)
        save_button = QPushButton("Сохранить")
        save_button.clicked.connect(self._save)
        close_button = QPushButton("Закрыть")
        close_button.clicked.connect(self.close)
        footer.addWidget(save_button)
        footer.addWidget(close_button)
        root_layout.addLayout(footer)
        self.setCentralWidget(root)

    def _general_tab(self) -> QWidget:
        tab = QWidget()
        form = QFormLayout(tab)
        form.setFieldGrowthPolicy(QFormLayout.FieldGrowthPolicy.AllNonFixedFieldsGrow)

        self.browser_command = QLineEdit(self.config.browser_command)
        self.chatgpt_url = QLineEdit(self.config.chatgpt_url)
        self.open_new_tab = QCheckBox()
        self.open_new_tab.setChecked(self.config.open_new_tab)
        self.auto_copy = QCheckBox()
        self.auto_copy.setChecked(self.config.auto_copy)
        self.auto_paste = QCheckBox()
        self.auto_paste.setChecked(self.config.auto_paste)
        self.auto_send = QCheckBox("Автоматическая отправка появится в будущих версиях.")
        self.auto_send.setChecked(False)
        self.auto_send.setEnabled(False)
        self.copy_delay = self._spin(self.config.copy_delay_ms, 0, 10000, " мс")
        self.browser_delay = self._spin(self.config.browser_open_delay_ms, 0, 30000, " мс")
        self.paste_delay = self._spin(self.config.paste_delay_ms, 0, 10000, " мс")
        self.notifications = QCheckBox()
        self.notifications.setChecked(self.config.notifications_enabled)
        self.notifications_verbose = QCheckBox()
        self.notifications_verbose.setChecked(self.config.notifications_verbose)
        self.large_warning = QCheckBox()
        self.large_warning.setChecked(self.config.large_text_warning_enabled)
        self.max_chars = self._spin(self.config.max_chars, 1, 1_000_000, "")
        self.duplicate_window = self._spin(
            self.config.duplicate_action_window_ms, 0, 10000, " мс"
        )
        self.terminals = QPlainTextEdit("\n".join(self.config.terminal_app_ids))
        self.terminals.setMaximumHeight(120)

        form.addRow("Команда браузера", self.browser_command)
        form.addRow("URL ChatGPT", self.chatgpt_url)
        form.addRow("Открывать новую вкладку", self.open_new_tab)
        form.addRow("Автоматически копировать", self.auto_copy)
        form.addRow("Автоматически вставлять", self.auto_paste)
        form.addRow("Автоматически отправлять", self.auto_send)
        form.addRow("Задержка копирования", self.copy_delay)
        form.addRow("Ожидание браузера", self.browser_delay)
        form.addRow("Задержка перед вставкой", self.paste_delay)
        form.addRow("Уведомления", self.notifications)
        form.addRow("Подробные уведомления", self.notifications_verbose)
        form.addRow("Предупреждать о большом тексте", self.large_warning)
        form.addRow("Максимум символов", self.max_chars)
        form.addRow("Защита от повторного нажатия", self.duplicate_window)
        form.addRow("ID терминальных приложений", self.terminals)
        return tab

    def _translate_tab(self) -> QWidget:
        tab = QWidget()
        form = QFormLayout(tab)
        self.translate_url = QLineEdit(self.config.translate.url)
        self.translate_source = QLineEdit(self.config.translate.source_language)
        self.translate_target = QLineEdit(self.config.translate.target_language)
        self.translate_max_chars = self._spin(self.config.translate.max_chars, 1, 100_000, "")
        form.addRow("URL Google Translate", self.translate_url)
        form.addRow("Исходный язык", self.translate_source)
        form.addRow("Целевой язык", self.translate_target)
        form.addRow("Максимум символов в URL", self.translate_max_chars)
        return tab

    def _actions_tab(self) -> QWidget:
        tab = QWidget()
        layout = QVBoxLayout(tab)
        table = QTableWidget(len(ACTION_ROWS), 6)
        table.setHorizontalHeaderLabels(
            ["Включено", "Действие", "Команда", "Хоткей", "Prompt", "Сброс"]
        )
        table.verticalHeader().setVisible(False)
        table.setAlternatingRowColors(True)
        command_path = str(tool_path("ai-hotkeys") or Path.home() / ".local/bin/ai-hotkeys")

        for row, (command, title, hotkey) in enumerate(ACTION_ROWS):
            enabled = QCheckBox()
            enabled.setChecked(self.config.action_enabled(command))
            enabled.setStyleSheet("margin-left: 18px")
            self.action_checks[command] = enabled
            table.setCellWidget(row, 0, enabled)
            table.setItem(row, 1, QTableWidgetItem(title))
            full_command = f"{command_path} {command}"
            command_button = QPushButton("Копировать")
            command_button.setToolTip(full_command)
            command_button.clicked.connect(
                lambda _checked=False, value=full_command: self._copy_value(value)
            )
            table.setCellWidget(row, 2, command_button)
            table.setItem(row, 3, QTableWidgetItem(hotkey))

            edit_button = QPushButton("Изменить")
            reset_button = QPushButton("Восстановить")
            if command in {"ask", "translate"}:
                edit_button.setText("Не используется")
                edit_button.setEnabled(False)
                reset_button.setEnabled(False)
            else:
                edit_button.clicked.connect(
                    lambda _checked=False, action=command: ActionEditor(action, self).exec()
                )
                reset_button.clicked.connect(
                    lambda _checked=False, action=command: restore_default_prompt(action, self)
                )
            table.setCellWidget(row, 4, edit_button)
            table.setCellWidget(row, 5, reset_button)

        header = table.horizontalHeader()
        header.setSectionResizeMode(QHeaderView.ResizeMode.ResizeToContents)
        header.setSectionResizeMode(1, QHeaderView.ResizeMode.Stretch)
        layout.addWidget(table)
        return tab

    def _hotkeys_tab(self) -> QWidget:
        tab = QWidget()
        layout = QVBoxLayout(tab)
        table = QTableWidget(len(HOTKEY_ROWS), 3)
        table.setHorizontalHeaderLabels(["Сочетание", "Команда", "Действие"])
        table.verticalHeader().setVisible(False)
        for row, (command, title, hotkey) in enumerate(HOTKEY_ROWS):
            table.setItem(row, 0, QTableWidgetItem(hotkey))
            table.setItem(row, 1, QTableWidgetItem(f"ai-hotkeys {command}"))
            table.setItem(row, 2, QTableWidgetItem(title))
        table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        layout.addWidget(table)
        open_button = QPushButton("Открыть настройки сочетаний клавиш KDE")
        open_button.clicked.connect(self._open_kde_shortcuts)
        layout.addWidget(open_button, alignment=Qt.AlignmentFlag.AlignLeft)
        return tab

    def _diagnostics_tab(self) -> QWidget:
        tab = QWidget()
        layout = QVBoxLayout(tab)
        self.report = QPlainTextEdit(diagnostic_report(self.config_path))
        self.report.setReadOnly(True)
        layout.addWidget(self.report, 1)

        buttons = QHBoxLayout()
        for label, callback in (
            ("Проверить clipboard", lambda: self._show_probe(False)),
            ("Проверить выделенный текст", lambda: self._show_probe(True)),
            ("Открыть тестовую вкладку ChatGPT", self._open_test_tab),
            ("Проверить автопаст", self._test_paste),
            ("Скопировать отчёт", self._copy_report),
        ):
            button = QPushButton(label)
            button.clicked.connect(callback)
            buttons.addWidget(button)
        buttons.addStretch(1)
        layout.addLayout(buttons)
        return tab

    def _current_config(self) -> Config:
        terminal_ids = tuple(
            line.strip() for line in self.terminals.toPlainText().splitlines() if line.strip()
        )
        values = {
            "browser_command": self.browser_command.text().strip(),
            "chatgpt_url": self.chatgpt_url.text().strip(),
            "open_new_tab": self.open_new_tab.isChecked(),
            "auto_copy": self.auto_copy.isChecked(),
            "auto_paste": self.auto_paste.isChecked(),
            "auto_send": False,
            "copy_delay_ms": self.copy_delay.value(),
            "browser_open_delay_ms": self.browser_delay.value(),
            "paste_delay_ms": self.paste_delay.value(),
            "notifications_enabled": self.notifications.isChecked(),
            "notifications_verbose": self.notifications_verbose.isChecked(),
            "large_text_warning_enabled": self.large_warning.isChecked(),
            "max_chars": self.max_chars.value(),
            "duplicate_action_window_ms": self.duplicate_window.value(),
            "terminal_app_ids": terminal_ids or self.config.terminal_app_ids,
            "translate": TranslateConfig(
                url=self.translate_url.text().strip(),
                source_language=self.translate_source.text().strip(),
                target_language=self.translate_target.text().strip(),
                max_chars=self.translate_max_chars.value(),
            ),
        }
        values.update(
            {f"{action}_enabled": checkbox.isChecked() for action, checkbox in self.action_checks.items()}
        )
        return replace(self.config, **values)

    def _save(self) -> None:
        self.config = self._current_config()
        try:
            save_config(self.config, self.config_path)
        except OSError as exc:
            QMessageBox.critical(self, "AI Hotkeys", f"Не удалось сохранить настройки:\n{exc}")
            return
        QMessageBox.information(self, "AI Hotkeys", "Настройки сохранены.")

    def _show_probe(self, primary: bool) -> None:
        probe = probe_clipboard(primary=primary)
        kind = "Primary Selection" if primary else "Clipboard"
        if not probe.available:
            message = f"{kind}: недоступен"
        else:
            message = f"{kind}: длина {probe.length}, SHA-256 {probe.digest or 'empty'}"
        QMessageBox.information(self, "AI Hotkeys", message)

    def _open_test_tab(self) -> None:
        if not self._begin_diagnostic_test("tab"):
            return
        if QMessageBox.question(
            self,
            "AI Hotkeys",
            "Проверка откроет новую вкладку ChatGPT. Продолжить?",
        ) != QMessageBox.StandardButton.Yes:
            return
        try:
            open_chatgpt(self._current_config())
        except BrowserError as exc:
            QMessageBox.critical(self, "AI Hotkeys", str(exc))

    def _test_paste(self) -> None:
        if not self._begin_diagnostic_test("paste"):
            return
        if QMessageBox.question(
            self,
            "AI Hotkeys",
            "Проверка автопаста откроет новую вкладку и временно изменит clipboard. Продолжить?",
        ) != QMessageBox.StandardButton.Yes:
            return
        text = "AI Hotkeys: проверка автоматической вставки"
        config = self._current_config()
        original: str | None = None
        try:
            original = read_text()
        except ClipboardError:
            pass

        pasted = False
        failure: Exception | None = None
        try:
            write_text(text)
            open_chatgpt(config)
            pasted = paste_prompt(config, text)
        except (ClipboardError, BrowserError) as exc:
            failure = exc
        finally:
            if original is not None:
                try:
                    write_text(original)
                except ClipboardError:
                    pass
        if failure is not None:
            QMessageBox.critical(self, "AI Hotkeys", str(failure))
            return
        message = (
            "Команда вставки выполнена. Исходный clipboard восстановлен."
            if pasted
            else "Автопаст недоступен. Исходный clipboard восстановлен."
        )
        QMessageBox.information(self, "AI Hotkeys", message)

    def _copy_report(self) -> None:
        report = diagnostic_report(self.config_path)
        try:
            write_text(report)
        except ClipboardError as exc:
            QMessageBox.critical(self, "AI Hotkeys", str(exc))
            return
        try:
            save_generated(report)
        except OSError:
            pass
        self.report.setPlainText(report)

    def _copy_value(self, value: str) -> None:
        try:
            write_text(value)
        except ClipboardError as exc:
            QMessageBox.critical(self, "AI Hotkeys", str(exc))

    def _open_kde_shortcuts(self) -> None:
        executable = tool_path("systemsettings") or tool_path("systemsettings6")
        if executable:
            try:
                subprocess.Popen([executable, "kcm_keys"], start_new_session=True)
                return
            except OSError:
                pass
        QMessageBox.information(
            self,
            "AI Hotkeys",
            "Откройте: Параметры системы → Клавиатура → Сочетания клавиш.",
        )

    def _begin_diagnostic_test(self, name: str) -> bool:
        now = time.monotonic_ns() / 1_000_000
        previous = self._last_diagnostic_test_ms.get(name, 0.0)
        if now - previous < self.config.duplicate_action_window_ms:
            return False
        self._last_diagnostic_test_ms[name] = now
        return True

    @staticmethod
    def _spin(value: int, minimum: int, maximum: int, suffix: str) -> QSpinBox:
        spin = QSpinBox()
        spin.setRange(minimum, maximum)
        spin.setValue(value)
        spin.setSuffix(suffix)
        return spin


def show_settings(config: Config, config_path: Path) -> int:
    app = QApplication.instance() or QApplication(sys.argv[:1])
    app.setApplicationName("AI Hotkeys")
    window = SettingsWindow(config, config_path)
    window.show()
    return app.exec()
