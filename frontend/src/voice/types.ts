/**
 * The slice of the live contract (docs: /tmp brief, "The live contract"; backend `prototype/api/board/live.py`) the
 * voice reads and writes. Lane B's `src/live/types.ts` holds the whole contract; once it lands these narrow to
 * re-exports of it. Shapes here follow the backend, never a screen.
 */

export type TurnMode = 'type' | 'ptt' | 'call'

export type VoiceOut =
  | { type: 'turn'; text: string; conversation_id: string | null; voice: boolean; mode: TurnMode }
  | { type: 'interrupt'; seq: number; spoken_upto_ms: number }

export type VoiceIn =
  | { type: 'speech'; up: boolean }
  | { type: 'turn_start'; turn_id?: string; conversation_id?: string }
  | { type: 'say'; turn_id?: string; seq: number; text: string; focus?: { ref: string; do: string; char: number }[] }
  | { type: 'audio_start'; turn_id?: string; seq: number; rate: number; format: string }
  | { type: 'audio_end'; turn_id?: string; seq: number; duration_ms: number }

/** What the voice needs from the live client: a way to send, and the conversation it is in. */
export interface VoiceLink {
  send(msg: VoiceOut): void
  conversationId?(): string | null
}
