from __future__ import annotations

from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from ai_hotkeys.prompts import render_prompt


class PromptTests(unittest.TestCase):
    def test_renders_text_placeholder(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            prompts = Path(directory)
            (prompts / "explain.txt").write_text("Explain:\n{{text}}", encoding="utf-8")
            with patch("ai_hotkeys.prompts.USER_PROMPTS_DIR", prompts), patch(
                "ai_hotkeys.prompts.BUILTIN_PROMPTS_DIR", prompts
            ):
                rendered = render_prompt("explain", "hello")

        self.assertEqual(rendered, "Explain:\nhello")

    def test_appends_placeholder_when_missing(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            prompts = Path(directory)
            (prompts / "rewrite.txt").write_text("Rewrite", encoding="utf-8")
            with patch("ai_hotkeys.prompts.USER_PROMPTS_DIR", prompts), patch(
                "ai_hotkeys.prompts.BUILTIN_PROMPTS_DIR", prompts
            ):
                rendered = render_prompt("rewrite", "hello")

        self.assertEqual(rendered, "Rewrite\n\nhello\n")


if __name__ == "__main__":
    unittest.main()
