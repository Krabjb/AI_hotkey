from __future__ import annotations

import os
import unittest
from unittest.mock import patch

from ai_hotkeys.browser import _paste_commands, paste_prompt
from ai_hotkeys.config import Config


class BrowserTests(unittest.TestCase):
    @patch("ai_hotkeys.browser.ydotool_ready", return_value=True)
    def test_wayland_paste_never_contains_enter(self, _ready) -> None:
        with patch.dict(os.environ, {"WAYLAND_DISPLAY": "wayland-0"}, clear=True):
            commands = _paste_commands()

        self.assertEqual(commands[0][0], "ydotool")
        self.assertNotIn("28:1", commands[0])
        self.assertNotIn("enter", " ".join(commands[0]).casefold())

    @patch("ai_hotkeys.browser.tool_path", return_value="/usr/bin/xdotool")
    @patch("ai_hotkeys.browser.ydotool_ready", return_value=False)
    def test_wayland_with_display_does_not_offer_xdotool(self, _ready, _tool) -> None:
        with patch.dict(
            os.environ,
            {"XDG_SESSION_TYPE": "wayland", "WAYLAND_DISPLAY": "wayland-0", "DISPLAY": ":0"},
            clear=True,
        ):
            self.assertEqual(_paste_commands(), [])

    @patch("ai_hotkeys.browser._paste_commands", return_value=[])
    @patch("ai_hotkeys.browser.time.sleep")
    @patch("ai_hotkeys.browser.write_text")
    def test_failed_paste_leaves_text_in_clipboard(self, write, _sleep, _commands) -> None:
        self.assertFalse(paste_prompt(Config(), "complete prompt"))
        write.assert_called_once_with("complete prompt")


if __name__ == "__main__":
    unittest.main()
