from __future__ import annotations

import unittest
from unittest.mock import patch

from ai_hotkeys.auto_copy import AutoCopyResult
from ai_hotkeys.config import Config
from ai_hotkeys.selection import acquire_text
from ai_hotkeys.session_cache import SessionState, text_hash


class SelectionTests(unittest.TestCase):
    @patch("ai_hotkeys.selection.save_source")
    @patch("ai_hotkeys.selection.copy_selected_text")
    @patch("ai_hotkeys.selection._read_primary", return_value="selected text")
    @patch("ai_hotkeys.selection.load_state", return_value=SessionState())
    def test_primary_selection_has_priority(self, _state, _primary, copy, save) -> None:
        result = acquire_text(Config())

        self.assertIsNotNone(result)
        self.assertEqual(result.text, "selected text")
        self.assertEqual(result.source, "primary")
        self.assertTrue(result.fresh)
        copy.assert_not_called()
        save.assert_called_once_with("selected text")

    @patch("ai_hotkeys.selection.save_source")
    @patch("ai_hotkeys.selection._read_clipboard", return_value="clipboard text")
    @patch(
        "ai_hotkeys.selection.copy_selected_text",
        return_value=AutoCopyResult(reason="unavailable"),
    )
    @patch("ai_hotkeys.selection._read_primary", return_value="")
    @patch("ai_hotkeys.selection.load_state", return_value=SessionState())
    def test_falls_back_to_clipboard(self, _state, _primary, _copy, _clipboard, save) -> None:
        result = acquire_text(Config())

        self.assertIsNotNone(result)
        self.assertEqual(result.text, "clipboard text")
        self.assertEqual(result.source, "clipboard")
        self.assertFalse(result.fresh)
        save.assert_called_once_with("clipboard text")

    @patch("ai_hotkeys.selection._read_clipboard", return_value="generated prompt")
    @patch("ai_hotkeys.selection._read_primary", return_value="")
    @patch("ai_hotkeys.selection.load_state")
    def test_generated_prompt_uses_last_source(self, state, _primary, _clipboard) -> None:
        state.return_value = SessionState(
            last_source="original text",
            last_source_hash=text_hash("original text"),
            last_generated_prompt_hash=text_hash("generated prompt"),
        )

        result = acquire_text(Config(auto_copy=False))

        self.assertIsNotNone(result)
        self.assertEqual(result.text, "original text")
        self.assertEqual(result.source, "session-cache")

    @patch("ai_hotkeys.selection._read_clipboard", return_value="generated prompt")
    @patch("ai_hotkeys.selection._read_primary", return_value="generated prompt")
    @patch("ai_hotkeys.selection.load_state")
    def test_own_generated_prompt_is_not_a_fresh_selection(self, state, _primary, _clipboard) -> None:
        state.return_value = SessionState(
            last_generated_prompt_hash=text_hash("generated prompt")
        )

        result = acquire_text(Config(auto_copy=False), fresh_only=True)

        self.assertIsNone(result)

    @patch("ai_hotkeys.selection._read_clipboard")
    @patch("ai_hotkeys.selection._read_primary", return_value="")
    @patch("ai_hotkeys.selection.load_state", return_value=SessionState(last_source="old"))
    def test_fresh_only_never_reads_old_clipboard(self, _state, _primary, clipboard) -> None:
        result = acquire_text(Config(auto_copy=False), fresh_only=True)

        self.assertIsNone(result)
        clipboard.assert_not_called()

    @patch(
        "ai_hotkeys.selection.copy_selected_text",
        return_value=AutoCopyResult(reason="unavailable"),
    )
    @patch("ai_hotkeys.selection._read_primary", return_value="same selection")
    @patch("ai_hotkeys.selection.load_state")
    def test_ask_does_not_treat_previous_primary_as_fresh(self, state, _primary, _copy) -> None:
        state.return_value = SessionState(
            last_source="same selection",
            last_source_hash=text_hash("same selection"),
        )

        result = acquire_text(Config(), fresh_only=True)

        self.assertIsNone(result)

    @patch("ai_hotkeys.selection.copy_selected_text")
    @patch("ai_hotkeys.selection._read_primary", return_value="same selection")
    @patch("ai_hotkeys.selection.load_state")
    def test_repeated_normal_action_uses_cached_source_without_copy(self, state, _primary, copy) -> None:
        state.return_value = SessionState(
            last_source="same selection",
            last_source_hash=text_hash("same selection"),
        )

        result = acquire_text(Config())

        self.assertIsNotNone(result)
        self.assertEqual(result.text, "same selection")
        self.assertEqual(result.source, "session-cache")
        copy.assert_not_called()


if __name__ == "__main__":
    unittest.main()
