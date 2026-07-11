from __future__ import annotations

import os
import unittest
from unittest.mock import patch

from ai_hotkeys.browser import _paste_commands


class BrowserTests(unittest.TestCase):
    @patch("ai_hotkeys.browser.ydotool_ready", return_value=True)
    def test_wayland_paste_never_contains_enter(self, _ready) -> None:
        with patch.dict(os.environ, {"WAYLAND_DISPLAY": "wayland-0"}, clear=True):
            commands = _paste_commands()

        self.assertEqual(commands[0][0], "ydotool")
        self.assertNotIn("28:1", commands[0])
        self.assertNotIn("enter", " ".join(commands[0]).casefold())


if __name__ == "__main__":
    unittest.main()
