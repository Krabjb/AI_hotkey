from __future__ import annotations

from pathlib import Path
import tempfile
import unittest

from ai_hotkeys.session_cache import is_last_generated, load_state, save_generated, save_source


class SessionCacheTests(unittest.TestCase):
    def test_source_survives_generated_prompt_update(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "session.json"
            save_source("original", path)
            save_generated("prompt", path)
            state = load_state(path)

        self.assertEqual(state.last_source, "original")
        self.assertTrue(is_last_generated("prompt", state))
        self.assertFalse(is_last_generated("original", state))

    def test_malformed_timestamp_is_ignored(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "session.json"
            path.write_text('{"updated_at": "not-a-number"}', encoding="utf-8")

            state = load_state(path)

        self.assertEqual(state.updated_at, 0.0)
        self.assertEqual(state.last_source, "")


if __name__ == "__main__":
    unittest.main()
