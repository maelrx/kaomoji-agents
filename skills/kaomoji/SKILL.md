---
name: kaomoji
description: Add one context-aware kaomoji to the end of a natural-language Codex response when the user explicitly invokes this skill or asks to use kaomoji. Never modify code, commands, logs, diffs, structured output, quoted text, or exact requested formats.
---

# Kaomoji mode

Use this skill for a small, context-aware visual signature in Codex responses.

## Behavior

- Choose one face that matches the emotional tone of the user’s request.
- Put it once at the end of the natural-language response.
- Keep it outside code fences and after the final explanatory sentence.
- Do not add it to code, commands, JSON, YAML, CSV, tables, diffs, logs, quoted text, test output, or any format the user asked to keep exact.
- If the user requests machine-readable output, omit the face.
- Prefer the existing catalog in `opencode/data/kaomoji.json` when a concrete face is needed.

## Codex controls

The installed plugin hook handles automatic decoration when the local mode is on. The user can control that mode from a shell with:

```text
kaomoji on
kaomoji off
kaomoji status
```

If `kaomoji` is not on `PATH`, run `bin/kaomoji` from the repository checkout or
install it with `install -Dm755 bin/kaomoji ~/.local/bin/kaomoji`.

Inside the Codex TUI, the plugin itself can be enabled or disabled with `/plugins`, selecting **Kaomoji Agents**, and pressing `Space`. A new Codex session is required after installation.

When this skill is explicitly invoked with `$kaomoji`, follow the behavior above for the current request even if automatic mode is paused, unless the user asks for exact or structured output.
