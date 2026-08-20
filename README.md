<div align="center">

# `(◕‿◕)` Kaomoji Agents

### A tiny emotional layer for terminal agents — calm, local, reversible.

<p>
  <a href="https://github.com/maelrx/kaomoji-agents/actions"><img src="https://img.shields.io/badge/tests-local%20%2B%20CI-8f7cff?style=for-the-badge" alt="Tests"></a>
  <a href="LICENSE"><img src="https://img.shields.io/badge/license-MIT-ff6bcb?style=for-the-badge" alt="MIT License"></a>
  <img src="https://img.shields.io/badge/Codex%20CLI-0.148.0-10a37f?style=for-the-badge" alt="Codex CLI 0.148.0">
  <img src="https://img.shields.io/badge/OpenCode-1.18.18-6e56cf?style=for-the-badge" alt="OpenCode 1.18.18">
</p>

<p>
  <img src="assets/kaomoji-agents.svg" width="128" alt="Kaomoji Agents logo">
</p>

<p><i>One face. One mood. Zero telemetry.</i></p>

</div>

Kaomoji Agents brings the kaomoji TUI experience originally built for OpenCode to Codex CLI in the format Codex can actually render today: a native OpenCode widget plus a silent Codex hook and an optional live companion panel.

It is deliberately small. It does not call an API, open a network connection, read credentials, rewrite responses after rendering, or touch project files.

## The experience

| Surface | What it adds | How to control it |
| --- | --- | --- |
| **OpenCode 1.x** | Animated kaomoji in the session status line, mood detection, rarity colors, and rare-face glow | `/kaomoji-on`, `/kaomoji-off`, `/kaomoji-status` |
| **Codex CLI** | A live companion panel with deterministic mood selection, rarity colors, and rare-face effects | `kaomoji live`, plus `kaomoji on/off/status` |
| **Codex skill** | An explicit, opt-in kaomoji for a response when you invoke `$kaomoji` | `$kaomoji` |
| **Codex plugin browser** | Native plugin-level availability control | `/plugins` → **Kaomoji Agents** → `Space` |

> **Important implementation detail**
>
> OpenCode exposes a public TUI slot API, so its adapter renders beside the status row. Codex 0.148.0 exposes skills, hooks, plugin lifecycle controls, and a built-in status-line picker, but not a public plugin render slot. The first Codex implementation used `UserPromptSubmit` context and appeared as hook text in the transcript; that behavior is intentionally gone.
>
> The current Codex adapter uses an asynchronous, silent hook only to select a face and write mood/rarity/activity to a local state file. `kaomoji live` renders that state in a small tmux pane, so the face stays alive beside the Codex TUI without polluting its output. No prompt text is saved. The explicit `$kaomoji` skill remains available when you actually want a face in a reply.
>
> This is the closest supported equivalent to OpenCode’s slot today. It deliberately does not inject ANSI drawing commands into Codex’s terminal surface, because that would fight Codex redraws and corrupt the TUI.

## Compatibility snapshot

Versions verified locally on **2026-08-20**:

| Tool | Version | Role in this project |
| --- | --- | --- |
| OpenCode | `1.18.18` | TUI plugin API and `@opencode-ai/plugin` target |
| Codex CLI | `codex-cli 0.148.0` | Plugin, skill, hook, and CLI command target |
| Python | `3.12.x` | Hook and `kaomoji` control command |
| tmux | `3.4` | Optional live companion surface |

The version badges describe the tested compatibility point, not a promise that future releases will keep every internal TUI contract unchanged.

## Install in Codex CLI

### From the public Git marketplace

```bash
codex plugin marketplace add maelrx/kaomoji-agents
codex plugin add kaomoji-agents@kaomoji-agents
```

Start a **new Codex session** after installation. If Codex asks to review the plugin hooks, open `/hooks` and trust the exact local hook definitions after reviewing them.

### Enable or pause the companion

The project command controls the live companion without uninstalling the plugin:

```bash
kaomoji on
kaomoji off
kaomoji status
```

If the repository is not on your `PATH`, run it directly:

```bash
./bin/kaomoji on
./bin/kaomoji off
./bin/kaomoji status
```

To make `kaomoji` available from every directory after cloning the repository:

```bash
install -Dm755 bin/kaomoji "${HOME}/.local/bin/kaomoji"
```

If you copy only the command, point it back at the checkout so the live panel
can load the full rarity catalog:

```bash
export KAOMOJI_PLUGIN_ROOT="$PWD"
```

The Codex plugin package provides the skill and silent synchronization hook; this
tiny companion executable is intentionally kept as a normal, inspectable CLI.

### Start the live Codex panel

Codex does not currently allow a plugin to register an arbitrary component in
its native TUI. Use tmux for a clean, redraw-safe companion surface:

```bash
tmux split-window -v -l 3 'kaomoji live'
codex
```

The panel reads only `$CODEX_HOME/kaomoji-agents.json` (normally
`~/.codex/kaomoji-agents.json`). The hook updates the selected mood, face,
rarity, and activity after each prompt without saving the prompt itself. You
can also run the panel in a second terminal:

```bash
kaomoji live
```

`Ctrl-C` closes only the panel. For a non-interactive smoke check, use
`kaomoji live --once`.

The native Codex control disables the whole plugin and its hooks:

```text
/plugins
```

Select **Kaomoji Agents** and press `Space`. The two controls are intentionally separate:

- `kaomoji off` keeps the plugin installed but pauses the live companion.
- `/plugins` + `Space` disables the installed plugin itself.

The state file is local to Codex at `$CODEX_HOME/kaomoji-agents.json` (normally `~/.codex/kaomoji-agents.json`). It contains no prompt or transcript.

## Install in OpenCode

The repository includes a ready-to-run TUI config and an explicit dependency boundary. From the repository root, install the adapter dependencies once:

```bash
npm install --prefix opencode --ignore-scripts --package-lock=false
```

Then start OpenCode with the repository TUI config:

```bash
OPENCODE_TUI_CONFIG="$PWD/opencode/tui.json" opencode
```

For a global install, copy the plugin and its catalog together into OpenCode’s config directory:

```bash
mkdir -p "${XDG_CONFIG_HOME:-$HOME/.config}/opencode/plugins" "${XDG_CONFIG_HOME:-$HOME/.config}/opencode/data"
cp opencode/plugins/kaomoji-tui.tsx "${XDG_CONFIG_HOME:-$HOME/.config}/opencode/plugins/"
cp opencode/data/kaomoji.json "${XDG_CONFIG_HOME:-$HOME/.config}/opencode/data/"
```

Then add the plugin file to the `plugin` array in your TUI config if it is not already present. Keep the existing entries in that file; merge this one rather than replacing the file.

Inside the OpenCode TUI, use the command palette or slash completion:

```text
/kaomoji-on
/kaomoji-off
/kaomoji-status
```

The OpenCode adapter persists its own display preference through the TUI key-value store, so turning the widget off does not remove the plugin.

## Repository layout

```text
kaomoji-agents/
├── .agents/plugins/marketplace.json  # Codex Git/local marketplace entry
├── .codex-plugin/plugin.json         # Codex plugin manifest
├── .github/workflows/ci.yml           # JSON + Python checks on push/PR
├── assets/kaomoji-agents.svg         # Marketplace identity asset
├── bin/kaomoji                       # on / off / status / live command
├── lib/kaomoji_core.py               # shared selector and atomic state
├── hooks/
│   ├── hooks.json                    # silent UserPromptSubmit + Stop hooks
│   └── kaomoji_hook.py               # local state synchronizer
├── opencode/
│   ├── data/kaomoji.json             # Shared face/mood/rarity catalog
│   ├── plugins/kaomoji-tui.tsx       # OpenCode TUI adapter
│   ├── package.json                  # OpenCode dependency boundary
│   └── tui.json                      # Ready-to-run TUI config
├── skills/kaomoji/
│   ├── SKILL.md                      # Codex skill instructions
│   └── agents/openai.yaml            # Skill picker metadata
├── tests/test_kaomoji.py             # State and hook tests
├── CHANGELOG.md
├── CONTRIBUTING.md
├── LICENSE
└── SECURITY.md
```

## Design principles

### Mood-aware, deterministic faces

The same prompt selects the same face for both adapters. Mood matching is intentionally lightweight and transparent: a small keyword catalog plus a fixed priority order. It is visual flavor, not sentiment analysis. The Codex companion uses the same catalog, rarity map, and FNV-1a selection strategy as the OpenCode widget.

### Safe by default

The Codex hook emits no model-visible instructions and never post-processes assistant output. It writes only the selected face, mood, rarity, and activity to a local JSON file. The live companion paints its own tmux line; the OpenCode adapter paints its own status-line slot.

### Local-only state

The only persisted state is the boolean mode plus the latest selected face, mood, rarity, and activity. No prompt, face history, transcript, credential, or telemetry is stored.

## Development

```bash
python3 -m unittest discover -s tests -v
python3 -m json.tool .codex-plugin/plugin.json >/dev/null
python3 -m json.tool .agents/plugins/marketplace.json >/dev/null
python3 -m json.tool hooks/hooks.json >/dev/null
python3 -m json.tool opencode/data/kaomoji.json >/dev/null
python3 -m json.tool opencode/tui.json >/dev/null
```

For the official integration contracts, see:

- [Codex plugins](https://developers.openai.com/codex/plugins/)
- [Codex skills](https://developers.openai.com/codex/skills/)
- [Codex hooks](https://developers.openai.com/codex/hooks/)
- [Codex developer commands](https://developers.openai.com/codex/cli/slash-commands/)
- [OpenCode plugins](https://dev.opencode.ai/docs/plugins/)
- [OpenCode TUI](https://dev.opencode.ai/docs/tui/)

The face catalog was originally sourced from [Symbl Kaomoji — emotions](https://symbl.cc/pt/kaomoji/emotions/).

## License

MIT © 2026 [maelrx](https://github.com/maelrx)
