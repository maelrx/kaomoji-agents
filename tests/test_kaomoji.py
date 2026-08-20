from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
BIN = ROOT / "bin" / "kaomoji"
HOOK = ROOT / "hooks" / "kaomoji_hook.py"


class KaomojiAgentsTest(unittest.TestCase):
    def run_command(self, home: Path, *args: str) -> subprocess.CompletedProcess[str]:
        environment = os.environ.copy()
        environment["CODEX_HOME"] = str(home)
        return subprocess.run(
            [sys.executable, str(BIN), *args],
            check=False,
            capture_output=True,
            text=True,
            env=environment,
        )

    def run_hook(self, home: Path, event: dict[str, object]) -> subprocess.CompletedProcess[str]:
        environment = os.environ.copy()
        environment["CODEX_HOME"] = str(home)
        environment["PLUGIN_ROOT"] = str(ROOT)
        return subprocess.run(
            [sys.executable, str(HOOK)],
            check=False,
            input=json.dumps(event),
            capture_output=True,
            text=True,
            env=environment,
        )

    def test_default_status_is_on_without_creating_state(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            home = Path(directory)
            result = self.run_command(home, "status")
            self.assertEqual(result.returncode, 0)
            self.assertIn("ON", result.stdout)
            self.assertFalse((home / "kaomoji-agents.json").exists())

    def test_on_and_off_are_reversible(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            home = Path(directory)
            self.assertEqual(self.run_command(home, "off").returncode, 0)
            state = json.loads((home / "kaomoji-agents.json").read_text(encoding="utf-8"))
            self.assertFalse(state["enabled"])
            self.assertIn("OFF", self.run_command(home, "status").stdout)

            self.assertEqual(self.run_command(home, "on").returncode, 0)
            state = json.loads((home / "kaomoji-agents.json").read_text(encoding="utf-8"))
            self.assertTrue(state["enabled"])
            self.assertIn("ON", self.run_command(home, "status").stdout)

    def test_disabled_hook_is_silent(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            home = Path(directory)
            self.run_command(home, "off")
            result = self.run_hook(home, {
                "hook_event_name": "UserPromptSubmit",
                "prompt": "corrija este bug",
            })
            self.assertEqual(result.returncode, 0)
            self.assertEqual(result.stdout, "")

    def test_prompt_hook_returns_context_aware_face(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            home = Path(directory)
            self.run_command(home, "on")
            result = self.run_hook(home, {
                "hook_event_name": "UserPromptSubmit",
                "prompt": "o deploy passou, comemore",
            })
            self.assertEqual(result.returncode, 0)
            payload = json.loads(result.stdout)
            context = payload["hookSpecificOutput"]["additionalContext"]
            self.assertEqual(payload["hookSpecificOutput"]["hookEventName"], "UserPromptSubmit")
            self.assertIn("Kaomoji mode is ON", context)
            catalog = json.loads(
                (ROOT / "opencode" / "data" / "kaomoji.json").read_text(
                    encoding="utf-8"
                )
            )
            self.assertTrue(
                any(face in context for face in catalog["faces"]["celebration"]),
                context,
            )

    def test_session_start_hook_is_supported(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            home = Path(directory)
            result = self.run_hook(home, {"hook_event_name": "SessionStart"})
            payload = json.loads(result.stdout)
            self.assertEqual(payload["hookSpecificOutput"]["hookEventName"], "SessionStart")
            self.assertIn("kaomoji off", payload["hookSpecificOutput"]["additionalContext"])


if __name__ == "__main__":
    unittest.main()
