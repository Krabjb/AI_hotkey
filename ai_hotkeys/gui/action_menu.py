from __future__ import annotations

from dataclasses import dataclass
import sys

from PySide6.QtCore import QEasingCurve, QPropertyAnimation, QSize, Qt
from PySide6.QtGui import QCloseEvent, QKeyEvent
from PySide6.QtWidgets import (
    QApplication,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QStyle,
    QVBoxLayout,
    QWidget,
)

from ..config import Config
from .theme import action_menu_stylesheet


@dataclass(frozen=True)
class MenuAction:
    command: str
    title: str
    description: str
    icon: QStyle.StandardPixmap


ACTIONS = (
    MenuAction("explain", "Explain", "Объяснить выделенный текст", QStyle.SP_MessageBoxInformation),
    MenuAction("translate", "Translate", "Перевести через Google Translate", QStyle.SP_ArrowRight),
    MenuAction("rewrite", "Rewrite", "Переписать грамотно", QStyle.SP_FileDialogDetailedView),
    MenuAction("error", "Error", "Разобрать ошибку", QStyle.SP_MessageBoxCritical),
    MenuAction("ask", "Ask", "Открыть текст в ChatGPT", QStyle.SP_DialogHelpButton),
    MenuAction("open", "Open ChatGPT", "Открыть пустой новый чат", QStyle.SP_ComputerIcon),
    MenuAction("settings", "Settings", "Открыть настройки", QStyle.SP_FileDialogInfoView),
)


class ActionCard(QPushButton):
    def __init__(self, action: MenuAction) -> None:
        super().__init__()
        self.setObjectName("actionCard")
        self.setMinimumHeight(112)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setAccessibleName(action.title)
        self.setAccessibleDescription(action.description)

        layout = QHBoxLayout(self)
        layout.setContentsMargins(12, 10, 12, 10)
        layout.setSpacing(10)

        icon = QLabel()
        icon.setFixedSize(30, 30)
        icon.setPixmap(QApplication.style().standardIcon(action.icon).pixmap(QSize(28, 28)))
        icon.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
        layout.addWidget(icon, alignment=Qt.AlignmentFlag.AlignTop)

        text_layout = QVBoxLayout()
        text_layout.setSpacing(4)
        text_layout.addStretch(1)
        title = QLabel(action.title)
        title.setObjectName("cardTitle")
        title.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
        description = QLabel(action.description)
        description.setObjectName("cardDescription")
        description.setWordWrap(True)
        description.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
        text_layout.addWidget(title)
        text_layout.addWidget(description)
        text_layout.addStretch(1)
        layout.addLayout(text_layout, 1)


class ActionMenu(QWidget):
    def __init__(self, config: Config) -> None:
        super().__init__()
        self.selected_action: str | None = None
        self.cards: list[QPushButton] = []
        self._animation: QPropertyAnimation | None = None

        self.setObjectName("actionMenu")
        self.setWindowTitle("AI Hotkeys")
        self.setWindowFlags(
            Qt.WindowType.FramelessWindowHint
            | Qt.WindowType.WindowStaysOnTopHint
            | Qt.WindowType.Tool
        )
        self.setFixedSize(680, 500)
        self.setStyleSheet(action_menu_stylesheet())

        root = QVBoxLayout(self)
        root.setContentsMargins(24, 20, 24, 24)
        root.setSpacing(8)

        title = QLabel("AI Hotkeys")
        title.setObjectName("menuTitle")
        subtitle = QLabel("Выберите действие")
        subtitle.setObjectName("menuSubtitle")
        root.addWidget(title)
        root.addWidget(subtitle)

        grid = QGridLayout()
        grid.setSpacing(10)
        root.addLayout(grid, 1)

        for index, item in enumerate(ACTIONS):
            card = ActionCard(item)
            if item.command not in {"open", "settings"}:
                card.setEnabled(config.action_enabled(item.command))
            card.clicked.connect(lambda _checked=False, command=item.command: self.choose(command))
            self.cards.append(card)
            grid.addWidget(card, index // 3, index % 3)

    def showEvent(self, event: object) -> None:
        super().showEvent(event)
        screen = self.screen() or QApplication.primaryScreen()
        if screen is not None:
            area = screen.availableGeometry()
            self.move(area.center() - self.rect().center())
        first_enabled = next((card for card in self.cards if card.isEnabled()), None)
        if first_enabled is not None:
            first_enabled.setFocus()
        self.setWindowOpacity(0.0)
        self._animation = QPropertyAnimation(self, b"windowOpacity", self)
        self._animation.setDuration(130)
        self._animation.setStartValue(0.0)
        self._animation.setEndValue(1.0)
        self._animation.setEasingCurve(QEasingCurve.Type.OutCubic)
        self._animation.start()

    def keyPressEvent(self, event: QKeyEvent) -> None:
        if event.key() == Qt.Key.Key_Escape:
            self.close()
            return
        if event.key() in (Qt.Key.Key_Left, Qt.Key.Key_Right, Qt.Key.Key_Up, Qt.Key.Key_Down):
            self._move_focus(event.key())
            return
        super().keyPressEvent(event)

    def closeEvent(self, event: QCloseEvent) -> None:
        event.accept()

    def choose(self, command: str) -> None:
        self.selected_action = command
        self.close()

    def _move_focus(self, key: Qt.Key) -> None:
        current = next((i for i, card in enumerate(self.cards) if card.hasFocus()), 0)
        delta = {
            Qt.Key.Key_Left: -1,
            Qt.Key.Key_Right: 1,
            Qt.Key.Key_Up: -3,
            Qt.Key.Key_Down: 3,
        }[key]
        for offset in range(1, len(self.cards) + 1):
            candidate = (current + delta * offset) % len(self.cards)
            if self.cards[candidate].isEnabled():
                self.cards[candidate].setFocus()
                break


def show_action_menu(config: Config) -> str | None:
    app = QApplication.instance() or QApplication(sys.argv[:1])
    app.setApplicationName("AI Hotkeys")
    window = ActionMenu(config)
    window.show()
    window.raise_()
    window.activateWindow()
    app.exec()
    return window.selected_action
