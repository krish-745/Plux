// Part 9 §9.2 (decision PC-20): three action levels, fixed in code. The model never chooses or raises a level.
// Pure logic, no React: tested in tests/copilot.test.mjs.

export type Level = "auto" | "offer" | "confirm"

type ActionLike = { type: string }

/** auto: view-only moves that may run without a tap. confirm: anything that changes the plan (part 4 §4.7).
 *  Every other type, including any new one until it is classified here, is a button (offer). */
export const LEVEL: Record<string, Level> = {
  open: "auto",
  practise: "auto", // opens the screen only; starts nothing
  back: "auto",
  close: "auto", // back to the page before the Professor's move (components/funda/actions.ts)
  focus: "auto",
  open_tab: "auto",
  open_source: "auto",
  show_hint: "auto",
  ask: "offer",
  choose_goal: "offer",
  choose_option: "offer",
  approve_proposal: "confirm",
  decline_proposal: "confirm",
  undo: "confirm",
  reject_course: "confirm",
  change_goal: "confirm",
}

export function levelOf(type: string): Level {
  return LEVEL[type] ?? "offer"
}

export type TurnFacts = {
  latest: boolean // the newest reply in the thread, just finished streaming
  replayed?: boolean // the server sent a stored reply again
  autoOk?: boolean // the server's word: not an aside, not flagged by guard(), not onboarding
  aside?: boolean
  setting: boolean // "Let the Professor move the screen"
  typing: boolean // the student is typing in the dock or an answer box
  already?: boolean // this reply's move has run once
}

/** Which action (if any) runs by itself; the rest stay buttons. At most one, and only the first auto one. */
export function planMoves<A extends ActionLike>(actions: A[], f: TurnFacts): { auto: A | null; buttons: A[] } {
  const may = f.latest && !f.replayed && f.autoOk === true && !f.aside && f.setting && !f.typing && !f.already
  const first = may ? actions.findIndex((a) => levelOf(a.type) === "auto") : -1
  if (first < 0) return { auto: null, buttons: actions }
  return { auto: actions[first], buttons: actions.filter((_, i) => i !== first) }
}

type FieldLike = { tagName?: string; value?: string; isContentEditable?: boolean; textContent?: string | null } | null

/** True when a field has focus and holds text: code never takes focus away from a field being typed in. */
export function isTyping(el: FieldLike): boolean {
  if (!el) return false
  const tag = (el.tagName ?? "").toLowerCase()
  if (tag === "textarea" || tag === "input") return (el.value ?? "").trim().length > 0
  if (el.isContentEditable) return (el.textContent ?? "").trim().length > 0
  return false
}

/** v2 since 2026-11-29: the default became "ask first", so a choice saved under the old default doesn't carry over. */
export const MOVE_KEY = "funda.copilot.moves.v2"

/** One saved choice per mode, so each keeps its own default. */
export function moveKey(speech: boolean): string {
  return `${MOVE_KEY}.${speech ? "speech" : "text"}`
}

/** Off by default in both modes: a move is offered as a suggestion card and runs only on a tap. Students who want
 *  hands-off moves turn it on per mode (revised answer to decision 16, 2026-11-29). */
export function movesOn(saved: string | null, _speech: boolean): boolean {
  void _speech
  return saved === "on"
}

/** The move to offer as a suggestion card ("Open your plan history?") when it won't run by itself. */
export function suggestionOf<A extends ActionLike>(actions: A[]): A | null {
  return actions.find((a) => levelOf(a.type) === "auto") ?? null
}

/** The pause between the reply's text landing and the countdown starting (§9.4). */
export const MOVE_DELAY_MS = 400
/** With the setting on, a move waits this long behind a visible "Opening … Cancel" chip before it runs. */
export const COUNTDOWN_MS = 3000
