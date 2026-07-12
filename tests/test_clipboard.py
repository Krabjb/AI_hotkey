from __future__ import annotations

import os
import unittest
from unittest.mock import patch

from ai_hotkeys.clipboard import _read_commands


class ClipboardCommandTests(unittest.TestCase):
    @patch("ai_hotkeys.clipboard.tool_path", return_value="/usr/bin/tool")
    def test_wayland_primary_selection_command(self, _which) -> None:
        with patch.dict(os.environ, {"WAYLAND_DISPLAY": "wayland-0"}, clear=True):
            commands = list(_read_commands(primary=True))

        self.assertEqual(
            commands[0],
            ["wl-paste", "--primary", "--type", "text", "--no-newline"],
        )

    @patch("ai_hotkeys.clipboard.tool_path", return_value="/usr/bin/tool")
    def test_x11_primary_selection_command(self, _which) -> None:
        with patch.dict(os.environ, {"XDG_SESSION_TYPE": "x11", "DISPLAY": ":0"}, clear=True):
            commands = list(_read_commands(primary=True))

        self.assertEqual(commands[0], ["xclip", "-selection", "primary", "-out"])


if __name__ == "__main__":
    unittest.main()
