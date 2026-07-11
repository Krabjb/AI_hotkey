from __future__ import annotations

from PySide6.QtGui import QPalette
from PySide6.QtWidgets import QApplication


def action_menu_stylesheet() -> str:
    app = QApplication.instance()
    palette = app.palette() if app is not None else QPalette()
    dark = palette.color(QPalette.ColorRole.Window).lightness() < 128

    if dark:
        panel = "#202226"
        card = "#292c31"
        card_hover = "#34383f"
        text = "#f3f4f6"
        muted = "#b5bac3"
        border = "#454a53"
        accent = "#70b7ff"
    else:
        panel = "#f7f8fa"
        card = "#ffffff"
        card_hover = "#edf5fc"
        text = "#20242a"
        muted = "#5f6670"
        border = "#cfd5dc"
        accent = "#1769aa"

    return f"""
        QWidget#actionMenu {{
            background: {panel};
            color: {text};
            border: 1px solid {border};
            border-radius: 8px;
        }}
        QLabel#menuTitle {{
            color: {text};
            font-size: 20px;
            font-weight: 600;
        }}
        QLabel#menuSubtitle {{ color: {muted}; font-size: 12px; }}
        QPushButton#actionCard {{
            background: {card};
            color: {text};
            border: 1px solid {border};
            border-radius: 6px;
            padding: 14px;
            text-align: left;
            font-size: 14px;
        }}
        QPushButton#actionCard:hover {{ background: {card_hover}; border-color: {accent}; }}
        QPushButton#actionCard:focus {{ border: 2px solid {accent}; padding: 13px; }}
        QPushButton#actionCard:disabled {{ color: {muted}; background: {panel}; }}
        QLabel#cardTitle {{ color: {text}; font-size: 14px; font-weight: 600; }}
        QLabel#cardDescription {{ color: {muted}; font-size: 12px; }}
    """
