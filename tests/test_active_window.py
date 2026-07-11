from __future__ import annotations

import os
import unittest
from unittest.mock import patch

from ai_hotkeys.active_window import ActiveWindow, is_terminal
from ai_hotkeys.auto_copy import _copy_command


class ActiveWindowTests(unittest.TestCase):
    def test_detects_konsole_by_app_id(self) -> None:
        window = ActiveWindow("org.kde.konsole", "shell", "kdotool")
        self.assertTrue(is_terminal(window, ("konsole", "kitty")))

    def test_detects_terminal_case_insensitively(self) -> None:
        window = ActiveWindow("", "Project — Alacritty", "kdotool")
        self.assertTrue(is_terminal(window, ("alacritty",)))

    def test_regular_application_is_not_terminal(self) -> None:
        window = ActiveWindow("google-chrome", "ChatGPT", "kdotool")
        self.assertFalse(is_terminal(window, ("konsole", "kitty")))

    def test_terminal_name_is_not_matched_inside_another_word(self) -> None:
        window = ActiveWindow("text-editor", "Barefoot notes", "kdotool")
        self.assertFalse(is_terminal(window, ("foot",)))

    @patch("ai_hotkeys.auto_copy.shutil.which", return_value="/usr/bin/xdotool")
    @patch("ai_hotkeys.auto_copy.ydotool_ready", return_value=True)
    def test_wayland_does_not_use_ydotool_for_xdotool_window(self, _ready, _which) -> None:
        with patch.dict(os.environ, {"WAYLAND_DISPLAY": "wayland-0", "DISPLAY": ":0"}, clear=True):
            command, backend = _copy_command(False, "xdotool")

        self.assertEqual(backend, "xdotool")
        self.assertEqual(command[-1], "ctrl+c")


if __name__ == "__main__":
    unittest.main()
