from __future__ import annotations

import unittest
from unittest.mock import patch

from ai_hotkeys.actions import _allow_text, run_action
from ai_hotkeys.config import Config
from ai_hotkeys.selection import SelectedText


class ActionTests(unittest.TestCase):
    @patch("ai_hotkeys.actions._deliver_text", return_value=0)
    @patch("ai_hotkeys.actions.acquire_text")
    def test_ask_delivers_only_raw_fresh_text(self, acquire, deliver) -> None:
        acquire.return_value = SelectedText("raw selection", "primary", True)

        result = run_action("ask", Config())

        self.assertEqual(result, 0)
        acquire.assert_called_once_with(Config(), fresh_only=True)
        deliver.assert_called_once_with("raw selection", Config())

    @patch("ai_hotkeys.actions._open_only", return_value=0)
    @patch("ai_hotkeys.actions.acquire_text", return_value=None)
    def test_ask_without_selection_opens_empty_chat(self, acquire, open_only) -> None:
        config = Config()

        result = run_action("ask", config)

        self.assertEqual(result, 0)
        acquire.assert_called_once_with(config, fresh_only=True)
        open_only.assert_called_once_with(config)

    def test_large_text_warning_can_be_disabled(self) -> None:
        selected = SelectedText("123456", "primary", True)
        config = Config(max_chars=5, large_text_warning_enabled=False)

        self.assertTrue(_allow_text(selected, config))

    @patch("ai_hotkeys.actions.notify")
    @patch("ai_hotkeys.actions.confirm_large_text", return_value=False)
    def test_large_text_can_be_cancelled(self, confirm, _notify) -> None:
        selected = SelectedText("123456", "primary", True)
        config = Config(max_chars=5, large_text_warning_enabled=True)

        self.assertFalse(_allow_text(selected, config))
        confirm.assert_called_once_with(6, 5)


if __name__ == "__main__":
    unittest.main()
