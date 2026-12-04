/*
 * The chat layer's own shapes. A conversation is a list of ChatMsg; Plux's side is played from a Script, a pure
 * function of what the student said or answered. assistant-ui only renders: these are converted for it in runtime.tsx.
 * No model writes any of this. The frontend never calls one.
 */

/** One choice in a form. `hint` is the quiet second half ("Prices and menus per event"). */
export type Opt = { id: string; label: string; hint?: string }

/** A question in a stepper: one at a time, with a count. `own` adds "Type your own" as the last row. */
export type StepQ = { id: string; q: string; options: Opt[]; multi?: boolean; own?: boolean }

/**
 * What the composer turns into. Four kinds:
 *   field  one labelled input
 *   pick   one of a few
 *   multi  any of many, with a search
 *   steps  a few questions, one at a time, "2 of 3"
 * `skip` adds a Skip that answers with `{ skipped: true }`.
 */
export type AskSpec =
  | { kind: 'field'; id: string; title: string; note?: string; label: string; placeholder?: string; value?: string; skip?: boolean }
  | { kind: 'pick'; id: string; title: string; note?: string; options: Opt[]; skip?: boolean }
  | { kind: 'multi'; id: string; title: string; note?: string; options: Opt[]; search: string; skip?: boolean }
  | { kind: 'steps'; id: string; title: string; questions: StepQ[]; skip?: boolean }

/** What an answered form holds. `steps` keeps each question's picks, and a typed answer as `own`. */
export type Answer =
  | { skipped: true }
  | { text: string }
  | { pick: string }
  | { picks: string[] }
  | { steps: Record<string, { picks: string[]; own?: string }> }

/** Cards Plux can put in the conversation. Each one draws itself from its args (cards.tsx). */
export type ToolName = 'ask' | 'calls' | 'steps' | 'progress' | 'summary' | 'did'

/** One thing Plux looks at or does. `fails` makes the first try fail (Retry brings it back); `asks` waits for Allow. */
export type Call = {
  id: string
  icon: string
  /** While it runs: "Reading your courses". */
  doing: string
  /** Once it's done: "Read your courses". */
  done: string
  /** What it found: "5 courses". */
  meta?: string
  ms: number
  fails?: { title: string; why: string }
  asks?: { title: string; note: string; no: string }
}
export type ToolPart = { type: 'tool'; id: string; name: ToolName; args: Record<string, unknown>; result?: unknown }
export type TextPart = { type: 'text'; text: string }
export type Part = TextPart | ToolPart

/** A file the student added. Local only: read in the browser, never sent anywhere. */
export type ChatFile = { id: string; name: string; type: 'image' | 'document' | 'file'; contentType?: string; src?: string; text?: string }

export type ChatMsg = { id: string; role: 'user' | 'assistant'; parts: Part[]; files?: ChatFile[] }

/** One beat of Plux's turn: a line, a card, or a pause. Beats play in order into one message. */
export type Beat = { say: string } | { tool: ToolName; args: Record<string, unknown> } | { wait: number }

/** What the student did: typed, or answered a card. */
export type Input = { kind: 'text'; text: string; files?: ChatFile[] } | { kind: 'answer'; tool: ToolName; id: string; value: unknown }

export type Suggestion = { prompt: string; title?: string }

export type Script = {
  /** Plux's first turn, shown at once. */
  open: Beat[]
  /** What the student can tap before typing. */
  suggestions?: (msgs: readonly ChatMsg[]) => Suggestion[]
  /** Plux's reply to what the student did. Pure: the same input and history give the same beats. */
  reply: (input: Input, msgs: readonly ChatMsg[]) => Beat[]
}
