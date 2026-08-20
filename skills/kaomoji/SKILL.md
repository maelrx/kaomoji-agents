---
name: kaomoji
description: Add one context-aware kaomoji to a Codex response only when the user explicitly invokes this skill or asks to use kaomoji. Never modify code, commands, logs, diffs, structured output, quoted text, or exact requested formats.
---

# Kaomoji mode

Use this skill only when the user explicitly asks for a kaomoji in the response.
The normal Codex experience stays clean: the plugin does not append a face to
every answer.

## Behavior

- Choose one face that matches the emotional tone of the user’s request.
- Put it once at the end of the natural-language response.
- Keep it outside code fences and after the final explanatory sentence.
- Do not add it to code, commands, JSON, YAML, CSV, tables, diffs, logs, quoted text, test output, or any format the user asked to keep exact.
- If the user requests machine-readable output, omit the face.
- Prefer the existing catalog in `opencode/data/kaomoji.json` when a concrete face is needed.

## Codex controls

The installed plugin hook is silent. It does not add model-visible context or
rewrite assistant output; it only synchronizes the local state used by the
optional live companion. Control that companion from a shell with:

```text
kaomoji on
kaomoji off
kaomoji status
```

If `kaomoji` is not on `PATH`, run `bin/kaomoji` from the repository checkout or
install it with `install -Dm755 bin/kaomoji ~/.local/bin/kaomoji`.

To see the live face beside Codex, open a small tmux pane and run:

```text
tmux split-window -v -l 3 'kaomoji live'
```

Then run `codex` in the other pane. The live panel follows the current prompt
semantically, keeps the same deterministic catalog as OpenCode, and renders
rarity colors plus legendary/mythic effects without touching the Codex transcript.

Inside the Codex TUI, the plugin itself can be enabled or disabled with
`/plugins`, selecting **Kaomoji Agents**, and pressing `Space`. A new Codex
session is required after installation.

When this skill is explicitly invoked with `$kaomoji`, follow the behavior above
for the current request, unless the user asks for exact or structured output.
