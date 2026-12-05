/**
 * The slice of the live contract the voice reads and writes. The whole contract is lane B's `src/live/types.ts`
 * (built from the backend's `prototype/api/board/live.py`); these are narrowed views of it.
 */
import type { AudioSink, ServerEvent, TurnMode } from '@/live/types'

export type { AudioSink, TurnMode }

export type VoiceOut =
  | { type: 'turn'; text: string; conversation_id: string | null; voice: boolean; mode: TurnMode }
  | { type: 'interrupt'; seq: number; spoken_upto_ms: number }

/** The events the voice listens to. */
export type VoiceIn = Extract<ServerEvent, { type: 'speech' | 'say' | 'audio_start' | 'audio_end' | 'turn_start' | 'beat' | 'graded' }>

/** What the voice needs to talk back: a way to send, and the conversation it is in. */
export interface VoiceLink {
  send(msg: VoiceOut): void
  conversationId?(): string | null
}

/** The live client's surface the voice binds to (src/live/client.ts LiveClient). */
export interface LiveClientLike {
  speechUp: boolean
  conversationId: string | null
  setAudioSink(sink: AudioSink | null): void
  on(fn: (e: ServerEvent) => void): () => void
  turn(text: string, opts?: { voice?: boolean; mode?: TurnMode }): unknown
  interrupt(seq: number, spoken_upto_ms: number): void
}
