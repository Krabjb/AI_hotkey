from __future__ import annotations

from pathlib import Path
from types import SimpleNamespace
import stat
import unittest
from unittest.mock import MagicMock, patch

from ai_hotkeys.input_backend import clear_input_cache, ydotool_status


class InputBackendTests(unittest.TestCase):
    def tearDown(self) -> None:
        clear_input_cache()

    def test_stale_ydotool_socket_is_not_ready(self) -> None:
        path = MagicMock(spec=Path)
        path.stat.return_value = SimpleNamespace(st_mode=stat.S_IFSOCK)
        with patch(
            "ai_hotkeys.input_backend.tool_path", return_value="/usr/bin/tool"
        ), patch(
            "ai_hotkeys.input_backend._socket_candidates", return_value=(path,)
        ), patch(
            "ai_hotkeys.input_backend.os.access", return_value=True
        ), patch(
            "ai_hotkeys.input_backend._can_connect", return_value=False
        ):
            clear_input_cache()
            status = ydotool_status()

        self.assertFalse(status.ready)
        self.assertFalse(status.socket_reachable)
        self.assertIn("stale", status.reason)


if __name__ == "__main__":
    unittest.main()
