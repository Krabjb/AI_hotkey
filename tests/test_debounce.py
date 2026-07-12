from __future__ import annotations

from pathlib import Path
import tempfile
import unittest

from ai_hotkeys.debounce import is_duplicate_action


class DebounceTests(unittest.TestCase):
    def test_same_action_within_window_is_ignored(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "debounce.json"
            self.assertFalse(is_duplicate_action("explain", 900, path=path, now_ms=1000))
            self.assertTrue(is_duplicate_action("explain", 900, path=path, now_ms=1500))

    def test_different_actions_do_not_block_each_other(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "debounce.json"
            self.assertFalse(is_duplicate_action("explain", 900, path=path, now_ms=1000))
            self.assertFalse(is_duplicate_action("rewrite", 900, path=path, now_ms=1100))


if __name__ == "__main__":
    unittest.main()
