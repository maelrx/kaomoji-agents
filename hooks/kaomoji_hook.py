#!/usr/bin/env python3
"""Keep the optional Codex live companion in sync without touching responses.

This hook intentionally writes no prompt instructions and does not emit
additional context.  The prompt is used transiently to choose a face; the
state file stores only the resulting mood/face/rarity and never the prompt.
"""

from __future__ import annotations

import json
import os
import sys
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "lib"))

from kaomoji_core import face_for, load_catalog, read_state, state_path, write_state  # noqa: E402


def enabled(state: dict[str, Any]) -> bool:
    return bool(state.get("enabled", True))


def handle(payload: dict[str, Any]) -> str:
    event_name = payload.get("hook_event_name")
    path = state_path()
    state = read_state(path)

    if event_name == "UserPromptSubmit":
        if not enabled(state):
            if path.exists():
                write_state(path, enabled=False, activity="disabled")
            return ""

        mood, face, rarity = face_for(
            str(payload.get("prompt", "")),
            load_catalog(os.environ.get("PLUGIN_ROOT")),
        )
        write_state(
            path,
            enabled=True,
            activity="working",
            mood=mood,
            face=face,
            rarity=rarity,
        )
        return ""

    if event_name == "Stop":
        if path.exists():
            write_state(path, activity="idle")
        # Stop hooks must return JSON when they exit successfully. This is a
        # control-only response: it adds no model context and does not alter
        # the turn.
        return json.dumps({"continue": True})

    return ""


def main() -> int:
    try:
        payload = json.load(sys.stdin)
    except (json.JSONDecodeError, TypeError):
        return 0
    if not isinstance(payload, dict):
        return 0

    output = handle(payload)
    if output:
        print(output)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
