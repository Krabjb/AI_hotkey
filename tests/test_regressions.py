from __future__ import annotations

import sys
import unittest
from unittest.mock import patch

from ai_hotkeys.config import Config
from ai_hotkeys.main import main
from ai_hotkeys.selection import SelectedText


class RegressionTests(unittest.TestCase):
    @patch("ai_hotkeys.actions._deliver_text", return_value=0)
    @patch("ai_hotkeys.actions.render_prompt", return_value="prompt")
    @patch("ai_hotkeys.actions.acquire_text")
    def test_chatgpt_prompt_actions_still_work(self, acquire, render, deliver) -> None:
        acquire.return_value = SelectedText("source", "primary", True)
        from ai_hotkeys.actions import run_action

        for action in ("explain", "rewrite", "error"):
            with self.subTest(action=action):
                self.assertEqual(run_action(action, Config()), 0)
        self.assertEqual(render.call_count, 3)
        self.assertEqual(deliver.call_count, 3)

    @patch("ai_hotkeys.main.is_duplicate_action", return_value=False)
    @patch("ai_hotkeys.main.run_action", return_value=0)
    @patch("ai_hotkeys.main.load_config", return_value=Config())
    def test_regular_cli_command_does_not_import_pyside(self, _load, _run, _debounce) -> None:
        before = {name for name in sys.modules if name.startswith("PySide6")}
        self.assertEqual(main(["explain"]), 0)
        after = {name for name in sys.modules if name.startswith("PySide6")}
        self.assertEqual(after, before)

    @patch("ai_hotkeys.main.is_duplicate_action", return_value=True)
    @patch("ai_hotkeys.main.run_action")
    @patch("ai_hotkeys.main.load_config", return_value=Config())
    def test_duplicate_cli_action_does_not_run(self, _load, run, _debounce) -> None:
        self.assertEqual(main(["explain"]), 0)
        run.assert_not_called()


if __name__ == "__main__":
    unittest.main()
