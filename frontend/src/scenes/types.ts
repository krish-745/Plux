/**
 * The Board's scene contract (BRD-10 to BRD-14, docs/genui-scenes.md).
 *
 * The model writes a Scene as JSON: which component, what data, and the beats of the lesson arc. It never gives
 * coordinates and never decides what is right. Each component lays itself out and works out every answer in code,
 * so a weak model can make a dull lesson but can't mark a right answer wrong (BRD-12).
 *
 * Framework-free on purpose: the backend can import this file to validate what it generates.
 */

export const KINDS = ['tree', 'funnel', 'stack', 'table', 'equation', 'contrast', 'schedule', 'matrix', 'timeline', 'quote', 'argument', 'cases', 'flow', 'chart', 'code', 'graph', 'sort', 'probtree', 'confusion'] as const
export type Kind = (typeof KINDS)[number]

/** One question asked on the board. `q` names a question the component knows how to answer. */
export interface Ask {
  q: string
  /** What the student reads. */
  prompt: string
  /** Extra input for the question, such as which cell of a product. */
  at?: number[]
  /** The answer the model believes is right, as an option id. Rejected if code disagrees. */
  claimed?: string
}

/** A beat says one line and may draw or mark parts of the board, or stop to ask. */
export interface Beat {
  say: string
  draw?: string[]
  mark?: string[]
  ask?: Ask
}

export interface Scene {
  v: 1
  /** The skill card this lesson teaches, by id. */
  card: string
  kind: Kind
  title: string
  data: unknown
  /** BRD-02 to BRD-05: why, build, rule, your turn. The arc's chapters are read off the beats in order. */
  beats: Beat[]
  /** BRD-04: the idea stated once, plainly, as one short chalk line (at most 9 words). Key terms go in *stars* and are
   * underlined on the board, as in the original's "Smaller goes *left*. Bigger goes *right*." */
  rule: string
  /** BRD-07: an unseen variant, answered with no help. */
  /** `title` is the variant's question, shown as the heading; then `ask.prompt` is the instruction under the drawing (V4). */
  variant: { data: unknown; ask: Ask; say: string; title?: string }
  /** BRD-08: open answer, graded against a fixed checklist. */
  sayBack: { prompt: string; checklist: { id: string; label: string; any: string[] }[] }
}

/** Something drawn on the board. Positions are computed by the component, in a 640 × 380 frame. `secret` parts give
 * the answer away, so they stay hidden until the student has answered. */
export type Part = { secret?: boolean } & (
  | { id: string; t: 'node'; x: number; y: number; label: string }
  | { id: string; t: 'edge'; x1: number; y1: number; x2: number; y2: number }
  | { id: string; t: 'slot'; x: number; y: number; label: string; x1: number; y1: number }
  | { id: string; t: 'bar'; x: number; y: number; w: number; h: number; label: string; value: string }
  | { id: string; t: 'cell'; x: number; y: number; w: number; h: number; label: string; head?: boolean }
  | { id: string; t: 'text'; x: number; y: number; label: string; size?: number; anchor?: 'start' | 'middle' | 'end'; mono?: boolean }
  /** A value waiting to be placed, drawn as the original Board's dashed ghost circle with a note under it. */
  | { id: string; t: 'key'; x: number; y: number; label: string; note: string }
  | { id: string; t: 'swatch'; x: number; y: number; w: number; h: number; fg: string; bg: string; label: string; size: number })

export interface Option {
  id: string
  label: string
}

export const W = 640
export const H = 380

/** A component: its own validation, layout and answers. Everything here is pure. */
export interface Component<D> {
  kind: Kind
  /** What the student sees it called. */
  name: string
  /** Problems with the data, in words. Empty means usable. */
  check(data: unknown): string[]
  parts(data: D): Part[]
  /** The questions this component can answer. */
  questions: string[]
  /** Problems with one question on this data, such as a tie that makes two answers right. */
  askErrors(data: D, ask: Ask): string[]
  options(data: D, ask: Ask): Option[]
  /** Where each option sits on the drawing, as part ids, so the student answers by tapping the drawing itself. Leave
   * it out, or return null, when the answer has no place to point at (a number); the options are then text choices. */
  points?(data: D, ask: Ask): Record<string, string[]> | null
  /** The right option id, computed. Never read from the scene. */
  answer(data: D, ask: Ask): string
  /** Why a wrong pick is wrong, from the data. */
  why(data: D, ask: Ask, pick: string): string
  /** The step-by-step walk-through (BRD-06), computed. */
  walk(data: D, ask: Ask): string[]
  /** Parts to light up once the answer is shown. */
  shows(data: D, ask: Ask): string[]
}
