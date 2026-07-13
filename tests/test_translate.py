from __future__ import annotations

from urllib.parse import parse_qs, urlsplit
import unittest
from unittest.mock import patch

from ai_hotkeys.actions import run_action
from ai_hotkeys.config import Config, TranslateConfig
from ai_hotkeys.google_translate import build_translate_url
from ai_hotkeys.selection import SelectedText


class TranslateTests(unittest.TestCase):
    def test_url_encodes_unicode_spaces_and_newlines(self) -> None:
        url = build_translate_url(Config(), "Привет мир\nвторая строка")
        query = parse_qs(urlsplit(url).query)

        self.assertEqual(query["text"], ["Привет мир\nвторая строка"])
        self.assertEqual(query["sl"], ["auto"])
        self.assertEqual(query["op"], ["translate"])

    def test_target_language_comes_from_config(self) -> None:
        config = Config(translate=TranslateConfig(target_language="de"))
        query = parse_qs(urlsplit(build_translate_url(config, "text")).query)
        self.assertEqual(query["tl"], ["de"])

    @patch("ai_hotkeys.actions.open_chatgpt")
    @patch("ai_hotkeys.actions.open_translate")
    @patch("ai_hotkeys.actions.acquire_text")
    def test_alt_t_opens_google_translate_not_chatgpt(self, acquire, translate, chatgpt) -> None:
        config = Config()
        acquire.return_value = SelectedText("исходный текст", "primary", True)

        self.assertEqual(run_action("translate", config), 0)

        acquire.assert_called_once_with(config, fresh_only=True)
        translate.assert_called_once_with(config, "исходный текст")
        chatgpt.assert_not_called()

    @patch("ai_hotkeys.actions.open_translate")
    @patch("ai_hotkeys.actions.acquire_text", return_value=None)
    def test_alt_t_without_fresh_text_opens_empty_translate(self, _acquire, translate) -> None:
        config = Config()
        self.assertEqual(run_action("translate", config), 0)
        translate.assert_called_once_with(config)

    @patch("ai_hotkeys.actions.notify")
    @patch("ai_hotkeys.actions.write_text")
    @patch("ai_hotkeys.actions.open_translate")
    @patch("ai_hotkeys.actions.acquire_text")
    def test_long_text_is_copied_without_truncation(self, acquire, translate, write, notify) -> None:
        text = "я" * 5001
        config = Config(translate=TranslateConfig(max_chars=5000))
        acquire.return_value = SelectedText(text, "primary", True)

        self.assertEqual(run_action("translate", config), 0)

        write.assert_called_once_with(text)
        translate.assert_called_once_with(config)
        self.assertIn("Текст слишком длинный", notify.call_args.args[0])


if __name__ == "__main__":
    unittest.main()
