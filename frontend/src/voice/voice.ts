/**
 * Plux's voice on the Board, in and out (04b §A.4, 04g, VOX-03).
 *
 * Out: the live client hands over `say`, `audio_start`, binary frames and `audio_end`; each line's clip waits until
 * the Board says that line, then plays from its first frame on one clock with the caption and the pointer
 * (`line()`). No clip, voice muted or speech down: the same line runs on the word timer, captions only.
 *
 * In: push to talk is the default (hold Space or the mic: the Board's `listening` flag). The clip is turned into text
 * on this device (Parakeet, stt.ts) and goes to the server as a `turn` with mode "ptt". A hands-free call is opt-in
 * (`call(true)`). Talking or pressing over Plux stops the sound at once and tells the server how much was heard
 * (`interrupt` with spoken_upto_ms); the lesson holds until the reply comes or the student resumes.
 */
import { proxy, subscribe } from 'valtio/vanilla'
import { RATE, encodeS16, splitFrame, synthLine, to16k } from './pcm'
import { PcmPlayer, type Clip, type Ctx } from './player'
import { runLine, timerClock, type Cue, type LineClock, type LineLog } from './lineClock'
import { Detector, joinFrames, openMic, type Mic } from './mic'
import { createStt, sttAvailable, type Stt } from './stt'
import type { AudioSink, LiveClientLike, TurnMode, VoiceIn, VoiceLink } from './types'

/** How long a line waits for its clip's first frame before it goes on as captions only. */
export const FIRST_FRAME_WAIT_MS = 1500
/** A line the server has said it will voice (a beat's say_seq) waits longer: a cold TTS's first frame took 3.2 s live. */
export const SERVER_FIRST_FRAME_MS = 4000
/** A press shorter than this is a tap, not speech: nothing is sent. */
export const MIN_CLIP_MS = 400
/** The live events the voice reads. */
const HEARS = new Set<string>(['speech', 'say', 'audio_start', 'audio_end', 'turn_start', 'beat', 'graded'])

export type VoicePhase = 'idle' | 'speaking' | 'recording' | 'transcribing' | 'hearing'

/** The parts of the Board's store the voice reads and writes. */
export interface BoardVoice {
  listening: boolean
  muted: boolean
  paused: boolean
}

export interface VoiceDeps {
  ctx?: () => Ctx | null
  stt?: Stt
  mic?: typeof openMic
  sttAvailable?: () => Promise<boolean>
}

const flag = (k: string) => {
  try {
    return typeof localStorage !== 'undefined' && localStorage.getItem(k) === '1'
  } catch {
    return false
  }
}

export function createVoice(deps: VoiceDeps = {}) {
  let audioCtx: AudioContext | null = null
  const ctx = deps.ctx ?? (() => audioCtx as unknown as Ctx | null)
  const player = new PcmPlayer(ctx)
  const stt = deps.stt ?? createStt()
  const mic = deps.mic ?? openMic
  let link: VoiceLink | null = null
  let board: BoardVoice | null = null
  let synthSeq = 1_000_000
  /** The server's own `speech {up}` (the synthetic run never overrides a real voice). */
  let serverSpeech = false

  const state = proxy({
    /** The server said speech is up (`speech {up}`); the synthetic timing run turns it on too. */
    speechUp: flag('funda.voice.synth'),
    /** Speech to text can run here: the mic works. False greys it. */
    sttUp: false,
    /** The student's own switch for Plux's voice (the Board's mute is the other). */
    on: true,
    /** The opt-in hands-free call. */
    call: false,
    phase: 'idle' as VoicePhase,
    /** The last thing the student said, as sent. */
    heard: '',
    /** A plain-words problem with the mic or speech to text, or ''. */
    problem: '',
    /** The lesson was held by a barge-in, so an empty turn lets it go on. */
    heldByBarge: false
  })

  const log: LineLog & ((what: string, at: number, extra?: Record<string, unknown>) => void) = (what, at, extra = {}) => {
    if (!flag('funda.debug.voice') || typeof window === 'undefined') return
    const w = window as unknown as { __fundaVoiceLog?: Record<string, unknown>[] }
    const c = player.current
    ;(w.__fundaVoiceLog ??= []).push({ what, at: Math.round(at), t: Math.round(performance.now()), seq: c?.seq ?? null, audio: c ? Math.round(c.now()) : null, ...extra })
  }

  const voiceOn = () => state.speechUp && state.on && !board?.muted

  /* ---------- voice out ---------- */

  /** Seqs the Board speaks itself: a beat's board_say lines (`say_seq`, sent before their say events) and the
   *  server's grade feedback. Only the Board's line clock plays these. */
  const boardSeqs = new Set<number>()
  /** A beat's one-seq board_say lines by their text, so the Board's line finds its clip before the say event lands. */
  const beatSeq = new Map<string, number>()
  function onEvent(ev: VoiceIn) {
    switch (ev.type) {
      case 'speech':
        serverSpeech = ev.up
        state.speechUp = ev.up || flag('funda.voice.synth')
        return
      case 'beat':
        for (const c of ev.beat.commands)
          if (c.command === 'board_say') {
            c.say_seq?.forEach((s) => boardSeqs.add(s))
            if (c.say_seq?.length === 1) beatSeq.set(c.text, c.say_seq[0]!)
          }
        return
      case 'graded':
        if (ev.feedback_say_seq !== undefined) boardSeqs.add(ev.feedback_say_seq)
        return
      case 'say': {
        const clip = player.expect(ev.seq, ev.text)
        /* A chat-reply line isn't on the Board: it plays on its own, in order, between Board lines. */
        if (clip && ev.beat === undefined && !boardSeqs.has(ev.seq) && voiceOn()) loose(clip)
        return
      }
      case 'audio_start':
        return void player.audioStart(ev.seq)
      case 'audio_end':
        return player.audioEnd(ev.seq, ev.duration_ms)
    }
  }
  /** PCM for a line (s16le bytes, or the samples as the live client hands them), and its end with the real duration. */
  const onAudio = (seq: number, frames: Uint8Array | Int16Array) =>
    player.audio(seq, frames instanceof Int16Array ? new Uint8Array(frames.buffer, frames.byteOffset, frames.byteLength) : frames)
  const onAudioEnd = (seq: number, ms: number) => player.audioEnd(seq, ms)
  /** The live client's audio hand-off (src/live AudioSink). */
  const sink: AudioSink = {
    onAudioStart: (seq) => void player.audioStart(seq),
    onAudio,
    onAudioEnd
  }

  /** A spoken line's seq from its text, when the Board knows it (b.seqOf); otherwise the clip is found by its text. */
  let seqOf: ((text: string) => number | undefined) | null = null
  let unbind: (() => void) | null = null
  /**
   * Plugs the voice into the live client: its audio sink, its `speech` and `say` events, and turns and interrupts
   * going back through it. `opts.turn` lets the Board send a heard turn its own way (so it shows in the thread).
   */
  function bindClient(client: LiveClientLike | null, opts: { seqOf?: (text: string) => number | undefined; turn?: (text: string, mode: TurnMode) => void } = {}) {
    unbind?.()
    unbind = null
    if (!client) return void (link = null)
    seqOf = opts.seqOf ?? null
    client.setAudioSink(sink)
    const off = client.on((e) => {
      if (HEARS.has(e.type)) onEvent(e as VoiceIn)
    })
    serverSpeech = client.speechUp
    state.speechUp = client.speechUp || flag('funda.voice.synth')
    link = {
      send: (m) => {
        if (m.type === 'interrupt') client.interrupt(m.seq, m.spoken_upto_ms)
        else if (opts.turn) opts.turn(m.text, m.mode)
        else void client.turn(m.text, { voice: m.voice, mode: m.mode })
      },
      conversationId: () => client.conversationId
    }
    unbind = () => {
      off()
      client.setAudioSink(null)
      link = null
      seqOf = null
    }
  }
  /** A binary socket frame as it came (4-byte seq, then PCM). */
  function onBinary(buf: ArrayBuffer | Uint8Array) {
    const f = splitFrame(buf)
    if (f) player.audio(f.seq, f.pcm)
  }

  /** Timing run only: a line the server can't voice gets a synthetic clip, streamed in 100 ms chunks like the
   *  server's (into the line's own clip when it has a seq). Off, the line keeps what it had. */
  function synthFor(text: string, into: Clip | null): Clip | null {
    if (!flag('funda.voice.synth')) return into
    const seq = into?.seq ?? ++synthSeq
    const clip = into ?? player.expect(seq, text)
    const pcm = encodeS16(synthLine(text))
    const step = (RATE / 10) * 2
    let at = 0
    const feed = () => {
      if (clip?.stopped) return
      if (at >= pcm.length) return player.audioEnd(seq, (pcm.length / 2 / RATE) * 1000)
      player.audio(seq, pcm.subarray(at, at + step))
      at += step
      setTimeout(feed, 25)
    }
    setTimeout(feed, 120) // the server's time to a first frame, roughly
    return clip
  }

  function ensureCtx() {
    if (deps.ctx || typeof window === 'undefined') return
    if (!audioCtx) {
      try {
        audioCtx = new AudioContext({ sampleRate: RATE, latencyHint: 'interactive' })
      } catch {
        audioCtx = null
      }
    }
    if (audioCtx?.state === 'suspended') void audioCtx.resume().catch(() => {})
  }

  /** This line's clip: by its seq when the Board knows it, else by its text; none when the voice is off. */
  function clipFor(text: string): Clip | null {
    if (!voiceOn()) return null
    const seq = seqOf?.(text)
    const bySeq = seq !== undefined ? player.get(seq) : null
    const early = !bySeq && serverSpeech && beatSeq.has(text) ? player.expect(beatSeq.get(text)!, text) : null
    const found = (bySeq && !bySeq.claimed && !bySeq.stopped ? bySeq : null) ?? player.find(text) ?? (early && !early.claimed ? early : null)
    return found && (found.hasAudio || serverSpeech) ? found : synthFor(text, found)
  }

  /** Waits (on the Board's ticks) for the clip's first frame; null when none came in time or sound is blocked. */
  async function firstSound(clip: Clip, tick: () => Promise<number>): Promise<Clip | null> {
    clip.claimed = true
    ensureCtx()
    /* A chat-reply line still playing finishes first (the Board waits on its own ticks), then this line's sound. */
    while (player.speaking) await tick()
    let waited = 0
    while (!clip.hasAudio && !clip.ended && !clip.stopped && waited < (serverSpeech ? SERVER_FIRST_FRAME_MS : FIRST_FRAME_WAIT_MS)) waited += Math.max(1, await tick())
    if (clip.hasAudio && !clip.stopped && ctx()?.state === 'running') return clip
    log('fallback', 0, { why: !clip.hasAudio ? 'no_audio' : 'blocked' })
    clip.stop()
    return null
  }

  /* Chat-reply lines: one at a time, never over a Board line, each from its first frame to its end. */
  const queue: Clip[] = []
  let pumping = false
  const sleep = (ms: number) => new Promise((r) => setTimeout(r, ms))
  function loose(clip: Clip) {
    queue.push(clip)
    if (!pumping) void pump()
  }
  async function pump() {
    pumping = true
    try {
      for (let c = queue.shift(); c; c = queue.shift()) await playLoose(c)
    } finally {
      pumping = false
    }
  }
  async function playLoose(c: Clip) {
    while (player.speaking) await sleep(50)
    if (c.claimed || c.stopped) return
    c.claimed = true
    ensureCtx()
    await Promise.race([c.firstFrame(), sleep(4000)])
    if (!c.hasAudio || c.stopped || ctx()?.state !== 'running') return void c.stop()
    player.current = c
    state.phase = 'speaking'
    c.start()
    log('loose', 0, { seq: c.seq })
    while (!c.done()) await sleep(50)
    if (player.current !== c) return
    player.current = null
    if (state.phase === 'speaking') state.phase = 'idle'
  }

  /**
   * Says one line on one clock. `tick` waits one Board tick (throwing when the run went stale) and returns the Board
   * ms it covered; `held` says the lesson is paused; `show(n)` shows the first n words. Resolves when the line ends.
   */
  async function line(text: string, o: { cues?: Cue[]; tick: () => Promise<number>; held?: () => boolean; show: (n: number) => void; minMs?: number }) {
    const found = clipFor(text)
    /* No sound in time, or the browser still blocks it: this line is captions only. */
    const clip = found ? await firstSound(found, o.tick) : null
    const clock: LineClock = clip ?? timerClock(text, undefined, o.minMs)
    if (clip) {
      player.current = clip
      state.phase = 'speaking'
    }
    let holding = false
    const tick = async () => {
      const h = !!o.held?.()
      if (clip && h !== holding) {
        holding = h
        const c = ctx()
        void (h ? c?.suspend() : c?.resume())?.catch(() => {})
      }
      return o.tick()
    }
    try {
      const r = await runLine({ text, cues: o.cues ?? [], clock, tick, show: o.show, log })
      return { ...r, voiced: !!clip }
    } finally {
      if (clip && player.current === clip) {
        player.current = null
        if (state.phase === 'speaking') state.phase = 'idle'
      }
    }
  }

  /** Barge-in: the sound stops at once, queued lines go, the server hears how much was said. */
  function barge() {
    const out = player.stopAll()
    if (!out) return false
    log('barge', out.spoken_upto_ms, { seq: out.seq })
    link?.send({ type: 'interrupt', seq: out.seq, spoken_upto_ms: out.spoken_upto_ms })
    if (board && !board.paused) {
      board.paused = true
      state.heldByBarge = true
    }
    return true
  }

  async function lineText(seq: number, ms = 800): Promise<string | null> {
    for (let waited = 0; ; waited += 40) {
      const t = player.get(seq)?.text
      if (t) return t
      if (waited >= ms) return null
      await sleep(40)
    }
  }

  /* ---------- voice in ---------- */

  const listeners = new Set<(text: string, mode: TurnMode) => void>()

  function sendTurn(text: string, mode: TurnMode) {
    state.heard = text
    log('turn', 0, { mode, chars: text.length })
    listeners.forEach((f) => f(text, mode))
    if (!link) {
      state.problem = 'Not connected to Plux, so this didn’t send. Try typing it.'
      return
    }
    link.send({ type: 'turn', text, conversation_id: link.conversationId?.() ?? null, voice: voiceOn(), mode })
    state.heldByBarge = false
  }

  /** A turn came to nothing (silence, a tap): a lesson held by the barge-in goes on. */
  function letGo() {
    if (state.heldByBarge && board) board.paused = false
    state.heldByBarge = false
  }

  async function finish(frames: Float32Array[], rate: number, mode: TurnMode) {
    const pcm = to16k(joinFrames(frames), rate)
    if ((pcm.length / 16000) * 1000 < MIN_CLIP_MS) {
      state.phase = 'idle'
      return letGo()
    }
    state.phase = 'transcribing'
    const t0 = performance.now()
    const clipMs = Math.round((pcm.length / 16000) * 1000) // before the worker takes the buffer
    try {
      const text = await stt.transcribe(pcm)
      log('heard', performance.now() - t0, { clip_ms: clipMs, text })
      if (text.replace(/[^a-z0-9]/gi, '').length >= 2) sendTurn(text, mode)
      else letGo()
    } catch (err) {
      log('stt-error', performance.now() - t0, { message: (err as Error).message })
      state.problem = 'Couldn’t make out the words. Try again, or type it.'
      letGo()
    } finally {
      if (state.phase === 'transcribing') state.phase = state.call ? 'hearing' : 'idle'
    }
  }

  type Press = { mic: Mic | null; frames: Float32Array[]; open: boolean }
  let ptt = null as Press | null

  async function pressStart() {
    ensureCtx()
    if (!state.sttUp) {
      // Talk with no speech to text on this build: the Board's toast says so, and the mic lets go at once.
      state.problem = 'Speech isn’t on in this build. Type instead: press /.'
      if (board) board.listening = false
      return
    }
    barge()
    if (state.call || ptt) return
    const p: Press = { mic: null, frames: [], open: true }
    ptt = p
    state.phase = 'recording'
    state.problem = ''
    try {
      const m = await mic((f) => void (p.open && p.frames.length < 1500 && p.frames.push(f)))
      p.mic = m
      if (!p.open) pressEnd()
    } catch {
      ptt = null
      state.phase = 'idle'
      state.problem = 'The mic is blocked. Allow it for this page, or type.'
    }
  }

  function pressEnd() {
    const p = ptt
    if (!p) return
    p.open = false
    if (!p.mic) return // still opening: pressStart finishes it
    ptt = null
    p.mic.close()
    void finish(p.frames, p.mic.rate, 'ptt')
  }

  /* The hands-free call: opt-in, one open mic, the detector decides when a turn starts and ends. */
  let callMic: Mic | null = null
  async function call(on: boolean) {
    if (on === state.call) return
    if (!on) {
      state.call = false
      callMic?.close()
      callMic = null
      state.phase = 'idle'
      return
    }
    if (!state.sttUp) return
    ensureCtx()
    const det = new Detector()
    let pre: Float32Array[] = []
    let utt: Float32Array[] | null = null
    try {
      state.call = true
      state.phase = 'hearing'
      callMic = await mic((f, db) => {
        if (!state.call || state.phase === 'transcribing') return
        const ms = (f.length / (callMic?.rate ?? 48000)) * 1000
        const heard = det.frame(db, ms, player.speaking)
        if (utt) utt.push(f)
        else {
          pre.push(f)
          if (pre.length > 8) pre.shift()
        }
        if (heard === 'barge') barge()
        if (heard === 'barge' || heard === 'start') {
          utt = pre
          pre = []
        } else if (heard === 'end' && utt) {
          const clip = utt
          utt = null
          void finish(clip, callMic?.rate ?? 48000, 'call')
        }
      })
    } catch {
      state.call = false
      state.phase = 'idle'
      state.problem = 'The mic is blocked. Allow it for this page, or type.'
    }
  }

  /* ---------- the Board ---------- */

  /** Hooks the voice to a Board's store: its listening flag is push to talk, its mute is the voice's. */
  let detach: (() => void) | null = null
  function attach(S: BoardVoice) {
    detach?.() // one Board at a time: a new mount replaces the last
    board = S
    let was = S.listening
    let wasMuted = S.muted
    const off = subscribe(S, () => {
      if (S.listening !== was) {
        was = S.listening
        if (was) void pressStart()
        else pressEnd()
      }
      if (S.muted !== wasMuted) {
        wasMuted = S.muted
        if (wasMuted) player.stopAll()
      }
    })
    const gesture = () => ensureCtx()
    if (typeof window !== 'undefined') {
      window.addEventListener('pointerdown', gesture, { capture: true })
      window.addEventListener('keydown', gesture, { capture: true })
    }
    void (deps.sttAvailable ?? sttAvailable)().then((ok) => (state.sttUp = ok))
    if (typeof window !== 'undefined' && flag('funda.debug.voice')) (window as unknown as { __fundaVoice?: unknown }).__fundaVoice = api
    const done = () => {
      off()
      void call(false)
      if (typeof window !== 'undefined') {
        window.removeEventListener('pointerdown', gesture, { capture: true })
        window.removeEventListener('keydown', gesture, { capture: true })
      }
      if (board === S) board = null
      if (detach === done) detach = null
    }
    detach = done
    return done
  }

  const api = {
    state,
    player,
    /** The live client registers itself here (send + conversation id). */
    connect: (l: VoiceLink | null) => void (link = l),
    /** The Board's hook-up: `voice.bindClient(client, { seqOf })` once the live client exists. */
    bindClient,
    sink,
    onEvent,
    onAudio,
    onAudioEnd,
    onBinary,
    line,
    barge,
    call,
    attach,
    /** Someone typed a turn while Plux talked: that cuts it off too. */
    typed: () => void barge(),
    /** The text of the server's line `seq` (its `say` event), waiting up to `ms` for it; null if it never came. */
    lineText,
    /** Each transcribed turn, for the chat to show what was heard. */
    onHeard: (f: (text: string, mode: TurnMode) => void) => (listeners.add(f), () => void listeners.delete(f)),
    /** Tests and the e2e run press and release directly. */
    pressStart,
    pressEnd
  }
  return api
}

export type Voice = ReturnType<typeof createVoice>
