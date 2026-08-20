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

sys.path.insert(0, str(ROOT / "lib"))

from kaomoji_core import face_for, load_catalog  # noqa: E402


class KaomojiAgentsTest(unittest.TestCase):
    def run_command(self, home: Path, *args: str) -> subprocess.CompletedProcess[str]:
        environment = os.environ.copy()
        environment["CODEX_HOME"] = str(home)
        environment["KAOMOJI_PLUGIN_ROOT"] = str(ROOT)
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
            self.assertEqual(state["activity"], "disabled")
            self.assertIn("OFF", self.run_command(home, "status").stdout)

            self.assertEqual(self.run_command(home, "on").returncode, 0)
            state = json.loads((home / "kaomoji-agents.json").read_text(encoding="utf-8"))
            self.assertTrue(state["enabled"])
            self.assertEqual(state["activity"], "idle")
            self.assertIn("ON", self.run_command(home, "status").stdout)

    def test_disabled_hook_is_silent_and_does_not_select_a_face(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            home = Path(directory)
            self.run_command(home, "off")
            result = self.run_hook(home, {
                "hook_event_name": "UserPromptSubmit",
                "prompt": "corrija este bug",
            })
            self.assertEqual(result.returncode, 0)
            self.assertEqual(result.stdout, "")
            state = json.loads((home / "kaomoji-agents.json").read_text(encoding="utf-8"))
            self.assertEqual(state["activity"], "disabled")
            self.assertNotIn("face", state)

    def test_prompt_hook_is_silent_and_writes_deterministic_state(self) -> None:
        prompt = "o deploy passou, comemore"
        with tempfile.TemporaryDirectory() as directory:
            home = Path(directory)
            self.run_command(home, "on")
            event = {"hook_event_name": "UserPromptSubmit", "prompt": prompt}
            first = self.run_hook(home, event)
            self.assertEqual(first.returncode, 0)
            self.assertEqual(first.stdout, "")

            state = json.loads((home / "kaomoji-agents.json").read_text(encoding="utf-8"))
            expected_mood, expected_face, expected_rarity = face_for(
                prompt, load_catalog(str(ROOT))
            )
            self.assertEqual(state["activity"], "working")
            self.assertEqual(state["mood"], expected_mood)
            self.assertEqual(state["face"], expected_face)
            self.assertEqual(state["rarity"], expected_rarity)
            self.assertNotIn("prompt", state)
            self.assertNotIn("additionalContext", first.stdout)

            self.run_hook(home, event)
            repeated = json.loads((home / "kaomoji-agents.json").read_text(encoding="utf-8"))
            self.assertEqual(repeated["face"], state["face"])

    def test_stop_hook_is_control_only_and_marks_panel_idle(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            home = Path(directory)
            self.run_command(home, "on")
            self.run_hook(home, {
                "hook_event_name": "UserPromptSubmit",
                "prompt": "pense neste problema",
            })
            result = self.run_hook(home, {"hook_event_name": "Stop"})
            self.assertEqual(result.returncode, 0)
            payload = json.loads(result.stdout)
            self.assertEqual(payload, {"continue": True})
            state = json.loads((home / "kaomoji-agents.json").read_text(encoding="utf-8"))
            self.assertEqual(state["activity"], "idle")

    def test_live_once_renders_current_face_without_ansi_when_requested(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            home = Path(directory)
            self.run_command(home, "on")
            self.run_hook(home, {
                "hook_event_name": "UserPromptSubmit",
                "prompt": "o deploy passou, comemore",
            })
            result = self.run_command(home, "live", "--once", "--no-color")
            self.assertEqual(result.returncode, 0)
            self.assertIn("Codex context", result.stdout)
            self.assertNotIn("\033[", result.stdout)
            state = json.loads((home / "kaomoji-agents.json").read_text(encoding="utf-8"))
            self.assertIn(state["face"], result.stdout)


if __name__ == "__main__":
    unittest.main()
