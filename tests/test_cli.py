from __future__ import annotations

from pathlib import Path
import subprocess
import unittest


ROOT = Path(__file__).resolve().parent.parent
SCRIPT = ROOT / "scripts" / "ai-hotkeys"


class CliSmokeTests(unittest.TestCase):
    def test_help(self) -> None:
        result = subprocess.run(
            [str(SCRIPT), "--help"],
            cwd=ROOT,
            check=False,
            capture_output=True,
            text=True,
            timeout=10,
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("menu", result.stdout)
        self.assertIn("doctor", result.stdout)

    def test_version(self) -> None:
        result = subprocess.run(
            [str(SCRIPT), "--version"],
            cwd=ROOT,
            check=False,
            capture_output=True,
            text=True,
            timeout=10,
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout.strip(), "AI Hotkeys 2.0.0")


if __name__ == "__main__":
    unittest.main()
