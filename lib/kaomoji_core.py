"""Shared, deterministic kaomoji selection and local state helpers.

The Codex hook and the optional live companion deliberately share this small
module.  No prompt text is persisted: only the selected mood, face, rarity,
and activity state are written to the local state file.
"""

from __future__ import annotations

import json
import os
import tempfile
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Mapping, Optional


DEFAULT_CATALOG: dict[str, Any] = {
    "faces": {
        "happy": ["(◕‿◕)", "(⌒‿⌒)", "(´▽`)", "(＾▽＾)", "(・∀・)", "(ᵔ◡ᵔ)"],
        "love": ["(◕‿◕)♡", "(♡˙︶˙♡)", "(´ ε ` )♡", "( ˘ ³˘)♥"],
        "hype": ["(✧ω✧)", "(☆ω☆)", "(≧◡≦)", "ヽ(・∀・)ﾉ"],
        "thinking": ["(・_・;)", "(＠＾◡＾)", "(￣ω￣)", "(¬‿¬)"],
        "nervous": ["(・_・;)", "(＠＾◡＾)", "(¬‿¬)", "(￢‿￢)"],
        "smug": ["(¬‿¬)", "(￢‿￢)", "(☞ﾟヮﾟ)☞"],
        "calm": ["( ˙▿˙ )", "(´ ω `)", "(￣ω￣)", "(─‿‿─)"],
        "celebration": ["＼(≧▽≦)／", "o(≧▽≦)o", "ヽ(o＾▽＾o)ノ", "ヽ(´▽`)/"],
    },
    "words": {
        "happy": [],
        "love": ["obrigad", "thanks", "thank", "amor", "lindo", "linda", "ador", "amei", "fofo", "cute", "♡", "❤", "<3", "paixão"],
        "hype": ["hype", "brabo", "insano", "épico", "epic", "legend", "monstro", "dahora", "da hora", "sick", "amazing", "incrível"],
        "thinking": ["?", "como", "por que", "porque", "what", "how", "why", "será", "dúvida", "explica", "entender"],
        "nervous": ["bug", "erro", "error", "fail", "crash", "quebr", "broken", "puta", "merda", "problema", "panic", "grr", "socorro", "perigo"],
        "smug": ["kkk", "lol", "hehe", "haha", "satanás", "diabolo", "zoeira", "malandr", "safad", "brincadeira", "joke", "😈", "doido", "louc"],
        "calm": ["ok", "beleza", "tranquilo", "relax", "calma", "meh", "tanto faz"],
        "celebration": ["parabéns", "yay", "hurray", "funcion", "works", "passou", "pronto", "sucesso", "ship", "deploy", "wow", "🎉", "conseguim", "finally"],
    },
    "priority": ["thinking", "nervous", "celebration", "love", "smug", "hype", "calm", "happy"],
    "rarity": {},
    "rarityColors": {
        "common": "#a7b0c0",
        "uncommon": "#6ee7b7",
        "rare": "#60a5fa",
        "epic": "#c084fc",
        "legendary": "#fbbf24",
        "mythic": "#fb7185",
    },
    "glowBright": "#fff7ad",
    "glowDim": "#f59e0b",
}

PRIORITY = tuple(DEFAULT_CATALOG["priority"])
RARITIES = ("common", "uncommon", "rare", "epic", "legendary", "mythic")


def state_path() -> Path:
    explicit = os.environ.get("KAOMOJI_STATE_FILE")
    if explicit:
        return Path(explicit).expanduser()
    codex_home = os.environ.get("CODEX_HOME")
    root = Path(codex_home).expanduser() if codex_home else Path.home() / ".codex"
    return root / "kaomoji-agents.json"


def read_state(path: Optional[Path] = None) -> dict[str, Any]:
    target = path or state_path()
    try:
        payload = json.loads(target.read_text(encoding="utf-8"))
        if isinstance(payload, dict):
            return payload
    except (FileNotFoundError, OSError, json.JSONDecodeError, TypeError):
        pass
    return {"enabled": True, "version": 2}


def write_state(path: Optional[Path] = None, **updates: Any) -> Path:
    """Atomically merge local state and return its path."""

    target = path or state_path()
    target.parent.mkdir(parents=True, exist_ok=True)
    payload = read_state(target)
    payload.setdefault("enabled", True)
    payload.update(updates)
    payload["version"] = 2
    payload["updated_at"] = datetime.now(timezone.utc).isoformat()

    with tempfile.NamedTemporaryFile(
        "w", encoding="utf-8", dir=target.parent, delete=False
    ) as handle:
        json.dump(payload, handle, ensure_ascii=False, indent=2)
        handle.write("\n")
        temporary = Path(handle.name)
    os.replace(temporary, target)
    return target


def _catalog_file(plugin_root: Optional[str] = None) -> Path:
    root = Path(plugin_root).expanduser() if plugin_root else Path(__file__).resolve().parents[1]
    return root / "opencode" / "data" / "kaomoji.json"


def _valid_catalog(payload: Any) -> bool:
    if not isinstance(payload, dict):
        return False
    faces = payload.get("faces")
    words = payload.get("words")
    priority = payload.get("priority")
    if not isinstance(faces, dict) or not isinstance(words, dict) or not isinstance(priority, list):
        return False
    if not all(isinstance(value, list) and all(isinstance(item, str) for item in value) for value in faces.values()):
        return False
    if not all(isinstance(value, list) and all(isinstance(item, str) for item in value) for value in words.values()):
        return False
    return all(isinstance(item, str) and item in faces for item in priority)


def load_catalog(plugin_root: Optional[str] = None) -> dict[str, Any]:
    try:
        payload = json.loads(_catalog_file(plugin_root).read_text(encoding="utf-8"))
        if _valid_catalog(payload):
            merged = dict(DEFAULT_CATALOG)
            merged.update(payload)
            return merged
    except (FileNotFoundError, OSError, json.JSONDecodeError, TypeError):
        pass
    return DEFAULT_CATALOG


def mood_for(prompt: str, catalog: Mapping[str, Any]) -> str:
    words = catalog["words"]
    priority = catalog["priority"]
    normalized = f" {prompt.lower()} "
    best = "happy"
    best_score = 0
    for mood in priority:
        score = 0
        for word in words.get(mood, []):
            if word == "?":
                hit = "?" in normalized
            elif len(word) <= 2:
                hit = f" {word} " in normalized
            else:
                hit = word in normalized
            score += int(hit)
        if score > best_score:
            best = mood
            best_score = score
    return best


def _fnv1a_utf16(value: str) -> int:
    """Match the OpenCode adapter's FNV-1a hash over JS UTF-16 code units."""

    digest = 0x811C9DC5
    encoded = value.encode("utf-16-le", "surrogatepass")
    for offset in range(0, len(encoded), 2):
        code_unit = encoded[offset] | (encoded[offset + 1] << 8)
        digest = ((digest ^ code_unit) * 0x01000193) & 0xFFFFFFFF
    return digest


def rarity_of(face: str, catalog: Mapping[str, Any]) -> str:
    rarity = catalog.get("rarity", {}).get(face, "common")
    return rarity if rarity in RARITIES else "common"


def face_for(prompt: str, catalog: Optional[Mapping[str, Any]] = None) -> tuple[str, str, str]:
    selected = catalog or DEFAULT_CATALOG
    mood = mood_for(prompt, selected)
    bucket = selected["faces"].get(mood) or selected["faces"]["happy"]
    index = _fnv1a_utf16(f"{mood}:{prompt}") % len(bucket)
    face = bucket[index]
    return mood, face, rarity_of(face, selected)


def hex_color(value: str, fallback: str = "#a7b0c0") -> tuple[int, int, int]:
    raw = value.lstrip("#")
    if len(raw) != 6:
        raw = fallback.lstrip("#")
    try:
        return int(raw[0:2], 16), int(raw[2:4], 16), int(raw[4:6], 16)
    except ValueError:
        return 167, 176, 192
