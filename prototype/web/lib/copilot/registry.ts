// Part 9 §9.3 (decision PC-21): screens declare what can be done on them. Each screen registers its moves while it
// is mounted; the dock sends the list with every turn, and checks a move against it again before running it.

import * as React from "react"

export type ScreenActionType = "focus" | "open_tab" | "open_source" | "show_hint"

type Moved = { type: string; payload?: Record<string, string>; source?: unknown }

export type ScreenAction = {
  type: ScreenActionType | string
  describe: string // one line for the model
  /** allowed values, e.g. { tab: ["week", "semester", "history"] }; a function is read when the turn is sent */
  args?: Record<string, string[]> | (() => Record<string, string[]>)
  run: (args: Record<string, string>, action?: Moved) => void | Promise<void>
}

const store = new Map<number, ScreenAction[]>()
let nextId = 1

/** Register a screen's moves; returns the function that removes them. */
export function registerScreenActions(list: ScreenAction[]): () => void {
  const id = nextId++
  store.set(id, list)
  return () => {
    store.delete(id)
  }
}

function argsOf(a: ScreenAction): Record<string, string[]> {
  try {
    return (typeof a.args === "function" ? a.args() : a.args) ?? {}
  } catch {
    return {}
  }
}

/** What the dock sends as `page.available`: types and allowed values, never the functions. */
export function availableActions(): { type: string; describe: string; args: Record<string, string[]> }[] {
  const out: { type: string; describe: string; args: Record<string, string[]> }[] = []
  for (const list of store.values())
    for (const a of list) {
      const have = out.find((o) => o.type === a.type)
      if (!have) {
        out.push({ type: a.type, describe: a.describe, args: argsOf(a) })
        continue
      }
      for (const [k, v] of Object.entries(argsOf(a))) have.args[k] = [...new Set([...(have.args[k] ?? []), ...v])]
    }
  return out
}

/** Is this move one the mounted screens offer, with values from their lists? */
export function allowed(type: string, payload: Record<string, string> = {}): ScreenAction | null {
  for (const list of store.values())
    for (const a of list) {
      if (a.type !== type) continue
      const allow = argsOf(a)
      const ok = Object.entries(payload).every(([k, v]) => allow[k]?.includes(v))
      if (ok) return a
    }
  return null
}

/** Run a screen move after checking it again on the client. False when no mounted screen allows it. */
export async function runScreenAction(action: Moved): Promise<boolean> {
  const a = allowed(action.type, action.payload ?? {})
  if (!a) return false
  await a.run(action.payload ?? {}, action)
  return true
}

export function isScreenAction(type: string): boolean {
  return type === "focus" || type === "open_tab" || type === "open_source" || type === "show_hint"
}

/** Registers on mount, removes on unmount. The latest `list` is used without re-registering on every render. */
export function useScreenActions(list: ScreenAction[]): void {
  const ref = React.useRef(list)
  React.useEffect(() => {
    ref.current = list
  })
  const shape = list.map((a) => a.type).join("|")
  React.useEffect(() => {
    const live: ScreenAction[] = ref.current.map((a, i) => ({
      type: a.type,
      describe: a.describe,
      args: () => argsOf(ref.current[i] ?? a),
      run: (args, action) => (ref.current[i] ?? a).run(args, action),
    }))
    return registerScreenActions(live)
  }, [shape])
}

/** The ids `focus` may target on this screen: every `data-ai-id` under the prefix that is in the page now. */
export function aiIds(prefix: string, max = 24): string[] {
  if (typeof document === "undefined") return []
  return Array.from(document.querySelectorAll<HTMLElement>(`[data-ai-id^="${prefix}."]`))
    .map((e) => e.dataset.aiId as string)
    .slice(0, max)
}

/** `focus`: scroll the element into view and outline it for 2 seconds. It never clicks. */
export function focusAiId(id: string): boolean {
  if (typeof document === "undefined") return false
  const el = document.querySelector<HTMLElement>(`[data-ai-id="${CSS.escape(id)}"]`)
  if (!el) return false
  const reduce = window.matchMedia?.("(prefers-reduced-motion: reduce)").matches
  el.scrollIntoView({ behavior: reduce ? "auto" : "smooth", block: "center" })
  el.setAttribute("data-ai-focus", "")
  window.setTimeout(() => el.removeAttribute("data-ai-focus"), 2000)
  return true
}

/** A focus move for a screen: its targets are the `data-ai-id`s under `prefix` on screen when the turn is sent. */
export function focusMove(prefix: string, describe: string): ScreenAction {
  return { type: "focus", describe, args: () => ({ target: aiIds(prefix) }), run: ({ target }) => void focusAiId(target) }
}
