# Changelog

## 1.1.0 — 2026-08-20

- Removed Codex response decoration and model-visible `UserPromptSubmit` context.
- Added a silent, asynchronous Codex state synchronizer for the optional live companion.
- Added `kaomoji live` with deterministic mood selection, rarity colors, and legendary/mythic effects.
- Added a shared selector/state module so Codex and OpenCode use the same catalog behavior.
- Documented the Codex TUI slot limitation and the tmux companion workflow.

## 1.0.0 — 2026-08-20

- Added the OpenCode TUI adapter with mood detection, rarity colors, animated rare faces, and `/kaomoji-on`, `/kaomoji-off`, and `/kaomoji-status` commands.
- Added a Codex plugin manifest, skill, and lifecycle hooks.
- Added the reversible `kaomoji on|off|status` command for Codex’s local response mode.
- Added a local Codex marketplace manifest for Git-based installation.
- Added tests, MIT licensing, compatibility metadata, and open-source contributor documentation.
