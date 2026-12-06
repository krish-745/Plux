/**
 * Voice for Talk and the Arena rooms (PRD v2 §3.4, VOX-01 to VOX-05). The Board has its own socket voice (voice.ts);
 * this one rides POST /api/plux/turn.
 *
 * In: hold to talk records the mic (mic.ts), and Parakeet turns the clip into text on this device (stt.ts, VOX-06).
 * Out: the turn's `reflex` ref plays first (R-101), then each `say` ref, fetched from the server voice by reference
 * (GET /api/students/{sid}/speech/tts, or /api/speech/tts for fixed lines), one at a time with the next fetched ahead.
 * Cutting in stops the sound at once and returns how many lines were fully heard, for POST /api/plux/heard (R-102).
 * No audio, or the voice down: nothing plays and the words still show (VOX-05).
 */
import { RATE, decodeS16, to16k } from './pcm'
import { joinFrames, openMic, type Mic } from './mic'
import { createStt, sttAvailable, type Stt } from './stt'

/** A press shorter than this is a tap, not speech. */
export const MIN_CLIP_MS = 400

export interface Say {
  say: string
  ref: string
}

type Ctx = Pick<AudioContext, 'state' | 'resume' | 'createBuffer' | 'createBufferSource' | 'destination'>

export interface TalkVoiceDeps {
  stt?: Stt
  mic?: typeof openMic
  available?: () => Promise<boolean>
  fetch?: typeof fetch
  ctx?: () => Ctx | null
  sid?: () => string
}

export type TalkPhase = 'idle' | 'recording' | 'transcribing' | 'speaking'

export interface TalkVoice {
  /** This build carries speech to text (the manifest lists Parakeet). */
  canHear(): Promise<boolean>
  /** Loads the speech-to-text model once; call it when the call starts. */
  warm(): Promise<void>
  /** Hold to talk: the mic opens. */
  hold(): Promise<void>
  /** Let go: the clip becomes text ('' for a tap or silence). */
  release(): Promise<string>
  /** Plays the reflex, if any, now. */
  reflex(ref: string): void
  /** Plays a reply's lines in order; resolves when they end or are cut. */
  speak(turnId: string | undefined, says: Say[]): Promise<void>
  /** Cut in: the sound stops; returns the turn and how many of its lines were fully heard, or null if silent. */
  stop(): { turnId: string; upto: number } | null
  phase(): TalkPhase
  close(): void
}

export function createTalkVoice(deps: TalkVoiceDeps = {}): TalkVoice {
  const stt = deps.stt ?? createStt()
  const mic = deps.mic ?? openMic
  const doFetch = deps.fetch ?? ((...a: Parameters<typeof fetch>) => fetch(...a))
  let audio: AudioContext | null = null
  const ctx = deps.ctx ?? (() => {
    if (typeof window === 'undefined') return null
    try {
      audio ??= new AudioContext({ sampleRate: RATE, latencyHint: 'interactive' })
    } catch {
      audio = null
    }
    return audio
  })
  const sid = deps.sid ?? (() => 'S028')
  let phase: TalkPhase = 'idle'
  let rec: { mic: Mic | null; frames: Float32Array[]; open: boolean; rate: number } | null = null

  // playback state: one reply at a time
  let gen = 0
  let src: AudioBufferSourceNode | null = null
  let playing: { turnId: string; played: number } | null = null

  const urlOf = (ref: string) =>
    ref.startsWith('tpl:') ? `/api/speech/tts?ref=${encodeURIComponent(ref)}` : `/api/students/${encodeURIComponent(sid())}/speech/tts?ref=${encodeURIComponent(ref)}`

  async function pcmOf(ref: string): Promise<Float32Array | null> {
    try {
      const r = await doFetch(urlOf(ref))
      if (!r.ok) return null
      return decodeS16(new Uint8Array(await r.arrayBuffer())).pcm
    } catch {
      return null
    }
  }

  function playPcm(pcm: Float32Array, my: number): Promise<boolean> {
    const c = ctx()
    if (!c || !pcm.length || my !== gen) return Promise.resolve(false)
    if (c.state === 'suspended') void c.resume().catch(() => {})
    const buf = c.createBuffer(1, pcm.length, RATE)
    buf.getChannelData(0).set(pcm)
    const s = c.createBufferSource()
    s.buffer = buf
    s.connect(c.destination)
    src = s
    return new Promise((done) => {
      s.onended = () => {
        if (src === s) src = null
        done(my === gen)
      }
      s.start()
    })
  }

  function stop(): { turnId: string; upto: number } | null {
    gen++
    const was = playing
    playing = null
    if (src) {
      try {
        src.stop()
      } catch {
        /* already ended */
      }
      src = null
    }
    if (phase === 'speaking') phase = 'idle'
    return was ? { turnId: was.turnId, upto: was.played } : null
  }

  async function speak(turnId: string | undefined, says: Say[]) {
    if (!says.length) return
    const my = ++gen
    playing = turnId ? { turnId, played: 0 } : null
    phase = 'speaking'
    let next = pcmOf(says[0]!.ref)
    for (let i = 0; i < says.length; i++) {
      const pcm = await next
      if (my !== gen) return
      if (i + 1 < says.length) next = pcmOf(says[i + 1]!.ref) // fetch ahead, one request at a time
      if (!pcm) continue // this line is captions only
      const whole = await playPcm(pcm, my)
      if (!whole) return
      if (playing) playing.played = i + 1
    }
    if (my === gen) {
      playing = null
      phase = 'idle'
    }
  }

  return {
    canHear: () => (deps.available ?? sttAvailable)(),
    warm: () => stt.load(),
    async hold() {
      stop()
      if (rec) return
      if (!stt.ready()) void stt.load().catch(() => {}) // loads while the student talks
      const r = { mic: null as Mic | null, frames: [] as Float32Array[], open: true, rate: 48000 }
      rec = r
      phase = 'recording'
      try {
        const m = await mic((f) => void (r.open && r.frames.length < 1500 && r.frames.push(f)))
        r.mic = m
        r.rate = m.rate
        if (!r.open) m.close()
      } catch (e) {
        rec = null
        phase = 'idle'
        throw e
      }
    },
    async release() {
      const r = rec
      rec = null
      if (!r) return ''
      r.open = false
      r.mic?.close()
      const pcm = to16k(joinFrames(r.frames), r.rate)
      if ((pcm.length / 16000) * 1000 < MIN_CLIP_MS) {
        phase = 'idle'
        return ''
      }
      phase = 'transcribing'
      try {
        if (!stt.ready()) await stt.load()
        const text = (await stt.transcribe(pcm)).trim()
        return text.replace(/[^a-z0-9]/gi, '').length >= 2 ? text : ''
      } finally {
        if (phase === 'transcribing') phase = 'idle'
      }
    },
    reflex(ref: string) {
      const my = gen
      void pcmOf(ref).then((pcm) => {
        if (pcm && my === gen && !src) void playPcm(pcm, my)
      })
    },
    speak,
    stop,
    phase: () => phase,
    close() {
      stop()
      rec?.mic?.close()
      rec = null
      void audio?.close().catch(() => {})
      audio = null
    }
  }
}
