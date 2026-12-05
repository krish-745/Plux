/**
 * The Board's one voice. The live client (src/live/) feeds it: `voice.connect(link)` once the socket is open, then
 * `voice.onEvent(ev)` for `speech`, `say`, `audio_start` and `audio_end`, and `voice.onAudio(seq, pcm)` /
 * `voice.onBinary(frame)` for the audio frames. LearnBoard's say() speaks through `voice.line()`.
 */
import { createVoice } from './voice'

export const voice = createVoice()
export { createVoice, type Voice } from './voice'
export type { VoiceIn, VoiceOut, VoiceLink, TurnMode } from './types'
export { charOfWord, drawPlan, strokeFloor } from './lineClock'
