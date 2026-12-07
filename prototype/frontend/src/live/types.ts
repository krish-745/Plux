/**
 * The Board's live channel, as the backend defines it (board-live brief, 5 Dec; lane A builds the server).
 * One WebSocket per Board session: `WS /api/board/live?student_id=<id>`. When a socket can't open, the same events come
 * as `text/event-stream` from `POST /api/board/live/turn`, and answers go as a plain POST.
 *
 * The backend owns these shapes. If one changes, change it here first: the client, the adapter, the mock and the voice
 * lane (src/voice/) all read this file.
 */

import type { ComposeLayoutT, ComposeT } from './schema/blocks'

/* ── Scene commands, as the backend compiles them (prototype/api/board/schema.py + runtime.py) ── */

export type Slot = 'main' | 'left' | 'right' | 'top' | 'bottom' | 'a' | 'b' | 'c' | 'd'
export type Template = 'single' | 'split' | 'stack' | 'grid2x2'
export type BeatName = 'placement' | 'why' | 'build' | 'rule' | 'your_turn' | 'feedback' | 'transfer' | 'say_back'
export type WriteKind = 'text' | 'math' | 'code' | 'list' | 'callout' | 'quote'
export type WriteStyle = 'plain' | 'rule' | 'muted'
export type MarkStyle = 'circle' | 'underline' | 'highlight' | 'arrow'
export type AskKind = 'choose' | 'fill' | 'tap' | 'type'

/** A focus tag inside compiled Board text: the target to point at, from this character offset of the clean text. */
export interface SceneFocus { target: string; action: 'point' | 'circle' | 'zoom' | 'underline'; offset: number }

/** Component data as the backend checks it (board/components.py). Inputs only: the backend computes every answer. */
export type BackendComponent =
  | { component: 'tree'; keys: number[]; insert: number }
  | { component: 'funnel'; stages: { label: string; count: number }[] }
  | { component: 'stack'; function: 'factorial' | 'sum'; n: number }
  | { component: 'table'; columns: string[]; rows: { label: string; values: number[] }[]; op: 'at_least' | 'greater_than' | 'reach_impact_effort'; threshold?: number }
  | { component: 'equation'; formula: 'ltv_cac' | 'precision'; values: number[] }
  | { component: 'schedule'; processes: { label: string; arrive: number; burst: number }[] }
  | { component: 'matrix'; a: number[][]; b: number[][]; row: 0 | 1; column: 0 | 1 }
  | { component: 'contrast'; foreground: string; background: string; size: 'body' | 'large' }

export type Command =
  | { command: 'board_layout'; template: Template }
  | { command: 'board_clear'; region?: Slot | 'all'; keep?: string[] }
  | { command: 'board_write'; id: string; slot?: Slot; near?: string; kind?: WriteKind; content: string; style?: WriteStyle; focus?: SceneFocus[] }
  /** P1: `data` may be a compose (designed blocks in a template, never graded); the server sends its `layout`. */
  | { command: 'board_draw'; id: string; slot: Slot; data: BackendComponent | ComposeT; layout?: ComposeLayoutT }
  | { command: 'board_step'; component_id: string; op: 'insert'; value: number }
  | { command: 'board_mark'; target: string; style: MarkStyle; from?: string }
  | { command: 'board_point'; target: string; hold_ms?: number }
  | { command: 'board_zoom'; target?: string; slot?: Slot; reset?: boolean; scale?: number; ms?: number }
  /** `say_seq`: the seqs of the `say` events this line is spoken as (a long line splits), sent before them. */
  | { command: 'board_say'; text: string; focus?: SceneFocus[]; say_seq?: number[] }
  /** Compiled: the backend adds the question it computed and, for choose/tap, the options (`option-<i>`). */
  | { command: 'board_ask'; component_id: string; ask: AskKind; prompt?: string; options?: { id: string; label: string }[] }
  | { command: 'board_variant'; component_id: string; data: BackendComponent }
  | { command: 'board_cite'; citation_id: string }
  | { command: 'board_checkpoint'; name: string }

export interface LiveBeat { name: BeatName; commands: Command[] }

/* ── Client → server ── */

export type TurnMode = 'type' | 'ptt' | 'call'
export type ClientMsg =
  | { type: 'turn'; text: string; conversation_id: string | null; voice: boolean; mode: TurnMode; /** Answer in chat only: never opens or switches a lesson. */ aside?: boolean; /** The card the student opened: the server teaches it rather than guessing from the text. */ skill_id?: string }
  | { type: 'answer'; session_id: string; beat: number; response: unknown }
  | { type: 'interrupt'; seq: number; spoken_upto_ms: number }
  | { type: 'ping' }

/* ── Server → client (every event carries turn_id) ── */

/** A focus tag on a spoken line: point at `ref` from character `char` of `text`. */
export interface SayFocus { ref: string; do: string; char: number }
export interface Latency { first_text_ms: number | null; first_beat_ms: number | null; first_audio_ms: number | null; total_ms: number | null }

export type ServerEvent = { turn_id?: string } & (
  | { type: 'turn_start'; conversation_id: string }
  | { type: 'text_delta'; text: string }
  | { type: 'tool'; name: string; args?: unknown; result_summary?: string }
  | { type: 'scene_start'; session_id: string; skill_id: string; title: string; source: 'stock' | 'cache' | 'model' | 'explain'; beats: number; opener?: 'stock' | 'explain' }
  | { type: 'beat'; session_id: string; index: number; beat: LiveBeat; beats?: number }
  /** Lane D: one command the moment it passes its lints; the full `beat` still follows, so this is a preview only. */
  | { type: 'command'; session_id: string; beat: number; index: number; command: Command }
  /** Lane D: the lesson is whole, or was cut after a failed repair (the beats already sent stay). */
  | { type: 'scene_end'; session_id: string; source: string; complete: boolean; stats: { first_command_ms?: number | null; first_beat_ms?: number | null; total_ms?: number | null; model_join_ms?: number | null } }
  /** `ref`: over the stream fallback (no audio frames) the line's audio is fetched by reference, /api/speech/tts. */
  | { type: 'say'; seq: number; text: string; focus: SayFocus[]; beat?: number; ref?: string }
  | { type: 'audio_start'; seq: number; rate: number; format: 'pcm_s16le' }
  | { type: 'audio_end'; seq: number; duration_ms: number }
  /** `answer`: the right option id (or value); `done`: the server has no more beats for this lesson (a pass on the
   *  placement check ends it). After a grade the server sends the next beats, up to the next one that asks. */
  /** Plux proposed a plan change on this turn: the Professor's Change card. No proposal id: the engine refused, and `text` says why. */
  | { type: 'change'; text: string; proposal?: { id: number } | null; actions?: unknown[] }
  | { type: 'graded'; session_id: string; beat: number; correct: boolean; answer?: unknown; answer_label?: string; feedback_say_seq?: number; done?: boolean }
  | { type: 'turn_end'; latency: Latency }
  | { type: 'error'; code: string; message: string }
  | { type: 'speech'; up: boolean }
  | { type: 'pong' }
  | { type: 'interrupted'; seq: number | null; stored: boolean; dropped: number[] }
)
export type EventOf<T extends ServerEvent['type']> = Extract<ServerEvent, { type: T }>

/** GET /api/board/students: demo-safe synthetic students only. */
export interface LiveStudent { id: string; persona: string; label: string }

/* ── The voice lane's hand-off (src/voice/) ──
 * Audio frames arrive as binary socket messages: the first 4 bytes are the `say` seq (uint32, little-endian), the rest
 * is PCM s16le at `rate` (24 kHz). The client strips the seq and hands the samples over in arrival order. Nothing is
 * spoken that the server didn't hold as text first. */
export interface AudioSink {
  /** Optional: a line's audio is about to start. */
  onAudioStart?(seq: number, rate: number, format: 'pcm_s16le'): void
  /** One chunk of PCM for line `seq`, in order. */
  onAudio(seq: number, frames: Int16Array): void
  /** Line `seq` has no more audio; `ms` is the clip's real duration (drives caption + focus timing). */
  onAudioEnd(seq: number, ms: number): void
}

/** Where the client's events come from right now. 'mock' replays a recorded stock lesson, only with `?mock`. */
export type Transport = 'ws' | 'sse' | 'mock'
