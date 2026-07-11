from __future__ import annotations

from pathlib import Path
import tempfile
import unittest

from ai_hotkeys.config import Config, load_config, save_config


class ConfigTests(unittest.TestCase):
    def test_round_trip_v2_config(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "config.toml"
            expected = Config(
                auto_copy=False,
                copy_delay_ms=450,
                browser_open_delay_ms=3100,
                paste_delay_ms=500,
                terminal_app_ids=("konsole", "kitty"),
                rewrite_enabled=False,
            )

            save_config(expected, path)

            self.assertEqual(load_config(path), expected)
            self.assertEqual(path.stat().st_mode & 0o777, 0o600)

    def test_v1_config_is_migrated_with_v2_defaults(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "config.toml"
            path.write_text(
                'browser_command = "google-chrome"\nmax_chars = 9000\nauto_paste = false\nauto_send = true\n',
                encoding="utf-8",
            )

            config = load_config(path)

            self.assertEqual(config.max_chars, 9000)
            self.assertFalse(config.auto_paste)
            self.assertTrue(config.auto_copy)
            self.assertFalse(config.auto_send)


if __name__ == "__main__":
    unittest.main()
