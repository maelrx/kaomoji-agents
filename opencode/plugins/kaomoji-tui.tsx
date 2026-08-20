/**
 * Kaomoji Agents — OpenCode TUI adapter.
 *
 * This keeps the original status-line widget, but packages it as a standalone
 * OpenCode plugin and adds explicit enable/disable/status commands.
 *
 * Source of the face catalog: https://symbl.cc/pt/kaomoji/emotions/
 */
/** @jsxImportSource @opentui/solid */

import { createSignal } from "solid-js"
import type { TuiPlugin, TuiPluginModule } from "@opencode-ai/plugin/tui"
import catalog from "../data/kaomoji.json"

type Mood = keyof typeof catalog.faces
type Rarity = "common" | "uncommon" | "rare" | "epic" | "legendary" | "mythic"

const FACES = catalog.faces as Record<Mood, string[]>
const WORDS = catalog.words as Record<Mood, string[]>
const PRIORITY = catalog.priority as Mood[]
const RARITY = catalog.rarity as Record<string, Rarity>
const RARITY_COLOR = catalog.rarityColors as Record<Rarity, string>

const rarityOf = (face: string): Rarity => RARITY[face] ?? "common"

const hslToHex = (h: number, s: number, l: number): string => {
  s /= 100
  l /= 100
  const k = (n: number) => (n + h / 30) % 12
  const a = s * Math.min(l, 1 - l)
  const f = (n: number) => l - a * Math.max(-1, Math.min(k(n) - 3, Math.min(9 - k(n), 1)))
  const to = (value: number) => Math.round(value * 255).toString(16).padStart(2, "0")
  return `#${to(f(0))}${to(f(8))}${to(f(4))}`
}

const hash = (value: string): number => {
  let result = 0x811c9dc5
  for (let index = 0; index < value.length; index++) {
    result = Math.imul(result ^ value.charCodeAt(index), 0x01000193) >>> 0
  }
  return result >>> 0
}

const moodFor = (text: string): Mood => {
  const normalized = ` ${text.toLowerCase()} `
  let best: Mood = "happy"
  let bestScore = 0

  for (const mood of PRIORITY) {
    let score = 0
    for (const word of WORDS[mood] ?? []) {
      const hit = word === "?"
        ? normalized.includes("?")
        : word.length <= 2
          ? normalized.includes(` ${word} `)
          : normalized.includes(word)
      if (hit) score++
    }
    if (score > bestScore) {
      bestScore = score
      best = mood
    }
  }
  return best
}

const tui: TuiPlugin = async (api) => {
  const [busy, setBusy] = createSignal<Record<string, boolean>>({})
  const [face, setFace] = createSignal("(◕‿◕)")
  const [tick, setTick] = createSignal(0)
  const [enabled, setEnabled] = createSignal(Boolean(api.kv.get("kaomoji.enabled", true)))

  let lastTopic = ""
  let timer: ReturnType<typeof setTimeout> | undefined

  const stop = () => {
    if (timer) clearTimeout(timer)
    timer = undefined
  }

  const anyBusy = () => Object.values(busy()).some(Boolean)

  const refresh = () => {
    const mood = moodFor(lastTopic)
    const bucket = FACES[mood]
    setFace(bucket[hash(`${mood}:${lastTopic}`) % bucket.length])
  }

  const nextDelay = () => {
    const rarity = rarityOf(face())
    if (rarity === "mythic") return 250 + Math.random() * 400
    if (rarity === "legendary") return 800 + Math.random() * 600
    return 6000 + Math.random() * 9000
  }

  const loop = () => {
    stop()
    if (!enabled() || !anyBusy()) return
    timer = setTimeout(() => {
      setTick(tick() + 1)
      if (rarityOf(face()) === "common" && Math.random() <= 0.2) {
        // Keep common faces calm and avoid unnecessary redraws.
      } else {
        refresh()
      }
      loop()
    }, nextDelay())
  }

  const setMode = (value: boolean) => {
    api.kv.set("kaomoji.enabled", value)
    setEnabled(value)
    if (value) {
      refresh()
      loop()
    } else {
      stop()
    }
    api.ui.toast({
      variant: value ? "success" : "info",
      title: "Kaomoji Agents",
      message: value ? "Modo ativado" : "Modo desativado",
    })
  }

  const showStatus = () => {
    api.ui.toast({
      variant: "info",
      title: "Kaomoji Agents",
      message: enabled() ? "Status: ativado" : "Status: desativado",
    })
  }

  api.lifecycle.onDispose(stop)

  const unregisterCommands = api.command?.register(() => [
    {
      title: "Kaomoji: ativar",
      value: "kaomoji.enable",
      category: "Kaomoji Agents",
      description: "Ativa o widget de kaomoji no status da sessão",
      slash: { name: "kaomoji-on", aliases: ["kaomoji-enable"] },
      onSelect: () => setMode(true),
    },
    {
      title: "Kaomoji: desativar",
      value: "kaomoji.disable",
      category: "Kaomoji Agents",
      description: "Desativa o widget sem remover o plugin",
      slash: { name: "kaomoji-off", aliases: ["kaomoji-disable"] },
      onSelect: () => setMode(false),
    },
    {
      title: "Kaomoji: status",
      value: "kaomoji.status",
      category: "Kaomoji Agents",
      description: "Mostra se o widget está ativo",
      slash: { name: "kaomoji-status" },
      onSelect: showStatus,
    },
  ])
  if (unregisterCommands) api.lifecycle.onDispose(unregisterCommands)

  api.event.on("session.next.prompted", (event) => {
    lastTopic = event.properties.prompt.text.trim()
    setTick(tick() + 1)
    if (enabled()) refresh()
  })

  api.event.on("session.status", (event) => {
    const { sessionID, status } = event.properties
    const isWorking = status.type !== "idle"
    setBusy((previous) => ({ ...previous, [sessionID]: isWorking }))
    if (isWorking && enabled()) refresh()
    loop()
  })

  api.event.on("session.idle", (event) => {
    setBusy((previous) => ({ ...previous, [event.properties.sessionID]: false }))
    loop()
  })

  // The status row starts after the session's left padding.
  const STATUS_X = 2
  const KAOMOJI_X = STATUS_X + 1 + 8 + 2 + 13 + 2
  const KAOMOJI_Y = 1

  api.slots.register({
    order: 900,
    slots: {
      app() {
        if (!enabled() || api.route.current.name !== "session") return null
        const current = face()
        const rarity = rarityOf(current)
        let foreground = RARITY_COLOR[rarity]
        let bold = false

        if (rarity === "legendary") {
          foreground = tick() % 2 === 0 ? catalog.glowBright : catalog.glowDim
          bold = true
        } else if (rarity === "mythic") {
          foreground = hslToHex((tick() * 24) % 360, 100, 60)
          bold = true
        }

        return (
          <box position="absolute" left={KAOMOJI_X} bottom={KAOMOJI_Y} height={1} flexDirection="row" alignItems="center">
            <text fg={foreground} bold={bold}>{current}</text>
          </box>
        )
      },
    },
  })

  loop()
}

const plugin: TuiPluginModule & { id: string } = {
  id: "kaomoji",
  tui,
}

export default plugin
