#!/usr/bin/env python3
"""Codex hook that adds the active kaomoji preference to model context."""

from __future__ import annotations

import hashlib
import json
import os
import sys
from pathlib import Path
from typing import Any


DEFAULT_FACES = {
    "happy": ["(◕‿◕)", "(⌒‿⌒)", "(´▽`)", "(＾▽＾)", "(・∀・)", "(ᵔ◡ᵔ)"],
    "love": ["(◕‿◕)♡", "(♡˙︶˙♡)", "(´ ε ` )♡", "( ˘ ³˘)♥"],
    "hype": ["(✧ω✧)", "(☆ω☆)", "(≧◡≦)", "ヽ(・∀・)ﾉ"],
    "thinking": ["(・_・;)", "(＠＾◡＾)", "(￣ω￣)", "(¬‿¬)"],
    "nervous": ["(・_・;)", "(＠＾◡＾)", "(¬‿¬)", "(￢‿￢)"],
    "smug": ["(¬‿¬)", "(￢‿￢)", "(☞ﾟヮﾟ)☞"],
    "calm": ["( ˙▿˙ )", "(´ ω `)", "(￣ω￣)", "(─‿‿─)"],
    "celebration": ["＼(≧▽≦)／", "o(≧▽≦)o", "ヽ(o＾▽＾o)ノ", "ヽ(´▽`)/"],
}

DEFAULT_WORDS = {
    "happy": [],
    "love": ["obrigad", "thanks", "thank", "amor", "lindo", "linda", "ador", "amei", "fofo", "cute", "♡", "❤", "<3", "paixão"],
    "hype": ["hype", "brabo", "insano", "épico", "epic", "legend", "monstro", "dahora", "da hora", "sick", "amazing", "incrível"],
    "thinking": ["?", "como", "por que", "porque", "what", "how", "why", "será", "dúvida", "explica", "entender"],
    "nervous": ["bug", "erro", "error", "fail", "crash", "quebr", "broken", "puta", "merda", "problema", "panic", "grr", "socorro", "perigo"],
    "smug": ["kkk", "lol", "hehe", "haha", "satanás", "diabolo", "zoeira", "malandr", "safad", "brincadeira", "joke", "😈", "doido", "louc"],
    "calm": ["ok", "beleza", "tranquilo", "relax", "calma", "meh", "tanto faz"],
    "celebration": ["parabéns", "yay", "hurray", "funcion", "works", "passou", "pronto", "sucesso", "ship", "deploy", "wow", "🎉", "conseguim", "finally"],
}

PRIORITY = ["thinking", "nervous", "celebration", "love", "smug", "hype", "calm", "happy"]


def state_path() -> Path:
    explicit = os.environ.get("KAOMOJI_STATE_FILE")
    if explicit:
        return Path(explicit).expanduser()
    codex_home = os.environ.get("CODEX_HOME")
    return (Path(codex_home).expanduser() if codex_home else Path.home() / ".codex") / "kaomoji-agents.json"


def enabled() -> bool:
    try:
        state = json.loads(state_path().read_text(encoding="utf-8"))
    except (FileNotFoundError, OSError, json.JSONDecodeError, TypeError):
        return True
    return bool(state.get("enabled", True))


def load_catalog() -> tuple[dict[str, list[str]], dict[str, list[str]], list[str]]:
    plugin_root = os.environ.get("PLUGIN_ROOT")
    if not plugin_root:
        return DEFAULT_FACES, DEFAULT_WORDS, PRIORITY
    catalog = Path(plugin_root) / "opencode" / "data" / "kaomoji.json"
    try:
        payload = json.loads(catalog.read_text(encoding="utf-8"))
        faces = payload.get("faces")
        words = payload.get("words")
        priority = payload.get("priority")
        valid_faces = isinstance(faces, dict) and all(
            isinstance(value, list) and all(isinstance(item, str) for item in value)
            for value in faces.values()
        )
        valid_words = isinstance(words, dict) and all(
            isinstance(value, list) and all(isinstance(item, str) for item in value)
            for value in words.values()
        )
        valid_priority = isinstance(priority, list) and all(
            isinstance(item, str) for item in priority
        )
        if valid_faces and valid_words and valid_priority:
            return faces, words, priority
    except (FileNotFoundError, OSError, json.JSONDecodeError, TypeError):
        pass
    return DEFAULT_FACES, DEFAULT_WORDS, PRIORITY


def mood_for(prompt: str, words: dict[str, list[str]], priority: list[str]) -> str:
    text = f" {prompt.lower()} "
    best = "happy"
    best_score = 0
    for mood in priority:
        score = 0
        for word in words.get(mood, []):
            if word == "?":
                hit = "?" in text
            elif len(word) <= 2:
                hit = f" {word} " in text
            else:
                hit = word in text
            score += int(hit)
        if score > best_score:
            best = mood
            best_score = score
    return best


def face_for(
    prompt: str,
    faces: dict[str, list[str]],
    words: dict[str, list[str]],
    priority: list[str],
) -> str:
    mood = mood_for(prompt, words, priority)
    bucket = faces.get(mood) or faces["happy"]
    digest = hashlib.sha256(f"{mood}:{prompt}".encode("utf-8")).digest()
    index = int.from_bytes(digest[:8], "big") % len(bucket)
    return bucket[index]


def context_for(
    prompt: str,
    faces: dict[str, list[str]],
    words: dict[str, list[str]],
    priority: list[str],
) -> str:
    face = face_for(prompt, faces, words, priority)
    return (
        "Kaomoji mode is ON for this turn. Finish the natural-language response with exactly one "
        f"context-aware kaomoji: {face}. Keep it outside code fences and do not alter code, "
        "commands, JSON, YAML, tables, diffs, logs, quoted text, or any exact format. Place it "
        "once at the very end. If the user explicitly requests machine-readable or exact output, "
        "honor that request and omit the kaomoji."
    )


def emit_context(event_name: str, text: str) -> None:
    print(json.dumps({
        "hookSpecificOutput": {
            "hookEventName": event_name,
            "additionalContext": text,
        }
    }, ensure_ascii=False))


def main() -> int:
    if not enabled():
        return 0
    try:
        payload: dict[str, Any] = json.load(sys.stdin)
    except (json.JSONDecodeError, TypeError):
        return 0

    event_name = payload.get("hook_event_name")
    faces, words, priority = load_catalog()
    if event_name == "UserPromptSubmit":
        emit_context(
            event_name,
            context_for(str(payload.get("prompt", "")), faces, words, priority),
        )
    elif event_name == "SessionStart":
        emit_context(
            event_name,
            "Kaomoji mode is ON. Add one context-aware kaomoji at the end of natural-language "
            "responses when the format allows it. Keep code, commands, structured output, logs, "
            "diffs, and exact requested formats unchanged. Use `kaomoji off` to pause the mode.",
        )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
