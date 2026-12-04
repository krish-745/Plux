"use client"

import * as React from "react"

import { api, post } from "@/lib/api"
import {
  browserVoice,
  loadSpeech,
  manifestHas,
  meter,
  micTone,
  openMic,
  recordClip,
  resolveStt,
  transcribe,
  type SpeechConfig,
  type SpeechPrefs,
} from "@/lib/speech/client"
import { KokoroSource, ServerSource, Player, type Line } from "@/lib/speech/player"
import { loadVoice } from "@/lib/speech/tts"
import { BARGE_MIN_MS, shouldIdlePause } from "@/lib/speech/hands-free-state"
import { clipStats, guardAudio } from "@/lib/speech/guard"
import { nextReflex, reflexForClip, reflexForDraft, type ReflexKey } from "@/lib/speech/reflex"
import { startHandsFree, type HandsFree } from "@/lib/speech/vad"

/** One transcribed segment. `handsFree`: it came from the voice detector, so more may follow after a pause. */
export type Heard = { text: string; overlapped: boolean; handsFree: boolean }

/** What the student's voice is doing, for the dock's draft (hands-free). start: talking, so hold the send. stop: a
 *  segment ended and is being transcribed; its words come through onHeard. misfire: that sound was too short to be
 *  speech. empty: a segment gave no words (the guard dropped it). The draft may go only when nobody is talking and
 *  no segment is still being transcribed: a slow model can finish the first half after the second half began. */
export type Voicing = "start" | "stop" | "misfire" | "empty" | "press" // press: the mic button (hold or tap)

/** What the mic button shows. preparing: the speech model is downloading; asking: the browser's mic prompt is up;
 *  listening: recording; transcribing: turning the clip into text on this device; error: the mic can't be used. */
export type MicState = "idle" | "preparing" | "asking" | "listening" | "transcribing" | "error"

/** A press shorter than this is a tap: the mic stays open until the next tap or a pause. Longer is push-to-talk. */
export const TAP_MS = 300
const SILENCE_STOP_MS = 2000 // tap mode: this long quiet after speech ends the clip
const NOTHING_STOP_MS = 8000 // tap mode: no speech at all for this long ends it
const MAX_LISTEN_MS = 30000
const LOUD = 0.12

/** Speech prefs before a student exists (onboarding). Off until the student chooses on the first screen; finish
 *  copies them to the new student (app/start/page.tsx). */
export const LOCAL_PREFS = "funda.onboarding.speech"
export function localPrefs(): SpeechPrefs {
  const base: SpeechPrefs = { speech_on: false, speech_lang: "en", speech_light: false, voice_mode: "hold",
                              voice_patience: "normal", speech_chosen: false }
  if (typeof window === "undefined") return base
  try {
    return { ...base, ...(JSON.parse(window.localStorage.getItem(LOCAL_PREFS) ?? "{}") as Partial<SpeechPrefs>) }
  } catch {
    return base
  }
}

function micMessage(e: unknown): string {
  const name = (e as { name?: string })?.name
  if (name === "NotAllowedError" || name === "SecurityError") return "MIC_BLOCKED"
  if (name === "NotFoundError" || name === "OverconstrainedError") return "MIC_MISSING"
  return "MIC_FAILED"
}

/** Speech for one student (Part 5 v4, v3): hold-to-talk or hands-free in (Whisper Hinglish or Moonshine), the
 *  Professor's voice out (Kokoro on this device, or Indus from our server). */
export function useSpeech(
  sid: string | null,
  onHeard: (h: Heard) => void,
  onBargeIn?: (spoken: number) => void,
  onVoicing?: (v: Voicing) => void
) {
  const [cfg, setCfg] = React.useState<SpeechConfig | null>(null)
  const [prefs, setPrefs] = React.useState<SpeechPrefs | null>(null)
  const [available, setAvailable] = React.useState(false) // config on, and this image carries the model
  const [loaded, setLoaded] = React.useState(false)
  const [progress, setProgress] = React.useState<number | null>(null)
  const [recording, setRecording] = React.useState(false)
  const [hearing, setHearing] = React.useState(false)
  const [playing, setPlaying] = React.useState(false)
  const [echo, setEcho] = React.useState<boolean | null>(null)
  const [error, setError] = React.useState<string | null>(null)
  const [handsFreeOn, setHandsFreeOn] = React.useState(false)
  const [voiceOk, setVoiceOk] = React.useState(false) // the engine is configured, and (Kokoro) this image carries it
  const [missed, setMissed] = React.useState(0) // clips the guard dropped (§5.4 step 4), for "I didn't catch that"
  const player = React.useRef<Player | null>(null)
  const mic = React.useRef<MediaStream | null>(null)
  const clip = React.useRef<ReturnType<typeof recordClip> | null>(null)
  const vad = React.useRef<HandsFree | null>(null)
  const heardRef = React.useRef(onHeard)
  const bargeRef = React.useRef(onBargeIn)
  const voicingRef = React.useRef(onVoicing)
  const barged = React.useRef(false)
  const releaseEarly = React.useRef(false) // released while the model was still loading: stop as soon as it records
  const [pressing, setPressing] = React.useState(false) // pressed, the model or mic isn't ready yet
  const [asking, setAsking] = React.useState(false)
  const [micError, setMicError] = React.useState<string | null>(null)
  const [startedAt, setStartedAt] = React.useState<number | null>(null)
  const latched = React.useRef(false) // tapped: stays open until the next tap or a pause
  const pressedAt = React.useRef(0)
  const skipRelease = React.useRef(false)
  const levelSubs = React.useRef(new Set<(l: number) => void>())
  const meterStop = React.useRef<(() => void) | null>(null)
  // hands-free (2026-11-30): what the strip shows. voiceSince: the detector hears a sound now, since when.
  const [voiceSince, setVoiceSince] = React.useState<number | null>(null)
  const voiceSinceRef = React.useRef<number | null>(null)
  const [hfPaused, setHfPaused] = React.useState<"you" | "idle" | null>(null)
  const lastVoiceAt = React.useRef(0)
  const bargeTimer = React.useRef<number | null>(null)
  const overlappedRef = React.useRef(false)
  const levelStop = React.useRef<(() => void) | null>(null)
  React.useEffect(() => {
    heardRef.current = onHeard
    bargeRef.current = onBargeIn
    voicingRef.current = onVoicing
  }, [onHeard, onBargeIn, onVoicing])

  React.useEffect(() => {
    let live = true
    api<SpeechConfig>("speech/config")
      .then(resolveStt) // turbo on WebGPU, or its CPU fallback on this device
      .then(async (c) => {
        if (!live) return
        setCfg(c)
        const stt = c.stt.model
        setAvailable(c.enabled && !!stt && (c.fake || (await manifestHas(stt))))
        const tts = browserVoice(c.tts) ? c.tts.model : null
        setVoiceOk(c.tts.available && (!browserVoice(c.tts) || c.fake || (!!tts && (await manifestHas(tts)))))
      })
      .catch(() => {})
    if (sid)
      api<SpeechPrefs>(`students/${sid}/speech`)
        .then((p) => live && setPrefs(p))
        .catch(() => {})
    else void Promise.resolve().then(() => live && setPrefs(localPrefs())) // before a student exists: this browser keeps it
    return () => {
      live = false
    }
  }, [sid])

  const getPlayer = React.useCallback(() => {
    if (!player.current) {
      player.current = new Player(cfg && browserVoice(cfg.tts) ? new KokoroSource(cfg) : new ServerSource())
      player.current.onState = setPlaying
    }
    return player.current
  }, [cfg])

  /** Start loading the Kokoro voice now, not on the reply's first line (2026-11-30, e2e/voice-gaps.mjs: loading on
   *  the first line added about 3 s of silence before the first word). Called when the student starts talking: the
   *  model's reply takes seconds anyway. Only once speech is on, so it is never a page-load download. */
  const warmVoice = React.useCallback(() => {
    if (!cfg || !browserVoice(cfg.tts) || !voiceOk || !prefs?.speech_on) return
    void loadVoice(cfg).catch(() => setVoiceOk(false))
  }, [cfg, voiceOk, prefs])

  const load = React.useCallback(async () => {
    if (!cfg || loaded) return
    setProgress(0)
    try {
      await loadSpeech(cfg, setProgress)
      setLoaded(true)
    } catch (e) {
      setError((e as Error).message)
    } finally {
      setProgress(null)
    }
  }, [cfg, loaded])

  const savePrefs = React.useCallback(
    async (p: Partial<SpeechPrefs>) => {
      if (!sid) {
        const next = { ...localPrefs(), ...p, ...("speech_on" in p ? { speech_chosen: true } : {}) }
        window.localStorage.setItem(LOCAL_PREFS, JSON.stringify(next))
        setPrefs(next)
        return
      }
      setPrefs(await post<SpeechPrefs>(`students/${sid}/speech`, p))
    },
    [sid]
  )

  const ensureMic = React.useCallback(async () => {
    if (mic.current) return mic.current
    setAsking(true)
    try {
      const m = await openMic()
      mic.current = m.stream
      setEcho(m.echo)
      setMicError(null)
      return m.stream
    } finally {
      setAsking(false)
    }
  }, [])

  // The reflex lane (PRD v2 R-101): a fixed line the moment the student stops, while STT and the model work.
  const lastReflex = React.useRef<ReflexKey | null>(null)
  const heldReflex = React.useRef(false) // a hold already said one: its draft's send mustn't say another
  const reflexLine = (k: ReflexKey): Line => ({ ref: `tpl:${k}`, sid: null })
  const primeReflex = React.useCallback(() => {
    // browser voice: made now in the worker; server voice: the tts container makes it now and keeps it in its cache
    if (cfg && cfg.tts.engine !== "indus" && voiceOk && prefs?.speech_on) getPlayer().prefetch(reflexLine(nextReflex(lastReflex.current)))
  }, [cfg, getPlayer, prefs, voiceOk])
  const playReflex = React.useCallback(() => {
    if (!cfg || !voiceOk || !prefs?.speech_on || getPlayer().playing) return false
    const k = nextReflex(lastReflex.current)
    lastReflex.current = k
    getPlayer().enqueue([reflexLine(k)])
    return true
  }, [cfg, getPlayer, prefs, voiceOk])
  /** The dock calls this as a spoken draft is sent: hands-free gets its reflex here, a hold already had one. */
  const reflexOnSend = React.useCallback(
    (text: string) => {
      if (heldReflex.current) heldReflex.current = false
      else if (reflexForDraft(text)) playReflex()
    },
    [playReflex]
  )

  const heardAudio = React.useCallback(async (audio: Float32Array, overlapped: boolean, held = false) => {
    setHearing(true)
    if (held) {
      const st = clipStats(audio) // before transcribe(), which hands the buffer to the worker
      if (reflexForClip(st, guardAudio(st))) heldReflex.current = playReflex()
    }
    try {
      const { text, dropped } = await transcribe(audio)
      if ((dropped || !text) && !held) voicingRef.current?.("empty")
      if (dropped) {
        // never reaches the grammar. Hold-to-talk answers it; hands-free stays quiet, since noise is what it drops
        if (held) {
          setMissed((n) => n + 1)
          if (voiceOk && prefs?.speech_on) getPlayer().enqueue([{ ref: "tpl:voice.not_heard", sid: null }])
        }
        return
      }
      if (text) heardRef.current({ text, overlapped, handsFree: !held })
    } catch (e) {
      setError((e as Error).message)
      if (!held) voicingRef.current?.("empty")
    } finally {
      setHearing(false)
    }
  }, [getPlayer, playReflex, prefs, voiceOk])

  const startHold = React.useCallback(async () => {
    voicingRef.current?.("press")
    warmVoice()
    getPlayer().unlock()
    if (getPlayer().playing) {
      barged.current = true
      const spoken = getPlayer().played
      getPlayer().stop()
      bargeRef.current?.(spoken)
    }
    primeReflex() // after any stop(), which drops lines made ahead
    releaseEarly.current = false
    setPressing(true)
    let stream: MediaStream
    try {
      await load()
      stream = await ensureMic()
    } catch (e) {
      setMicError(micMessage(e))
      latched.current = false
      return
    } finally {
      setPressing(false)
    }
    clip.current = recordClip(stream)
    setRecording(true)
    setStartedAt(Date.now())
    micTone(true)
    navigator.vibrate?.(10)
    startMeter(stream)
    if (releaseEarly.current) {  // released before recording began: end the clip right away
      releaseEarly.current = false
      const c = clip.current
      clip.current = null
      setRecording(false)
      stopMeter()
      void c.stop().then((audio) => heardAudio(audio, false, true))
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [ensureMic, getPlayer, heardAudio, load, primeReflex, warmVoice])

  /** The level meter for the button's bars, and the auto-stop for tap mode. One animation frame loop while open. */
  function startMeter(stream: MediaStream) {
    stopMeter()
    let m: ReturnType<typeof meter>
    try {
      m = meter(stream)
    } catch {
      return
    }
    const t0 = Date.now()
    let spoke = false
    let lastLoud = t0
    let raf = 0
    const tick = () => {
      const l = m.read()
      levelSubs.current.forEach((f) => f(l))
      const now = Date.now()
      if (l > LOUD) {
        spoke = true
        lastLoud = now
      }
      const quiet = spoke ? now - lastLoud > SILENCE_STOP_MS : now - t0 > NOTHING_STOP_MS
      if (now - t0 > MAX_LISTEN_MS || (latched.current && quiet)) {
        void stopRef.current()
        return
      }
      raf = window.requestAnimationFrame(tick)
    }
    raf = window.requestAnimationFrame(tick)
    meterStop.current = () => {
      window.cancelAnimationFrame(raf)
      m.close()
      levelSubs.current.forEach((f) => f(0))
    }
  }
  function stopMeter() {
    meterStop.current?.()
    meterStop.current = null
  }
  const stopRef = React.useRef<() => Promise<void>>(async () => {})

  /** Hands-free's level bars: the same meter, with none of tap mode's auto-stop. */
  function startLevel(stream: MediaStream) {
    stopLevel()
    let m: ReturnType<typeof meter>
    try {
      m = meter(stream)
    } catch {
      return
    }
    let raf = 0
    const tick = () => {
      const l = m.read()
      levelSubs.current.forEach((f) => f(l))
      raf = window.requestAnimationFrame(tick)
    }
    raf = window.requestAnimationFrame(tick)
    levelStop.current = () => {
      window.cancelAnimationFrame(raf)
      m.close()
      levelSubs.current.forEach((f) => f(0))
    }
  }
  function stopLevel() {
    levelStop.current?.()
    levelStop.current = null
  }
  function heardVoice(at: number | null) {
    voiceSinceRef.current = at
    setVoiceSince(at)
    if (at === null && bargeTimer.current) {
      window.clearTimeout(bargeTimer.current)
      bargeTimer.current = null
    }
  }
  /** Turning hands-free off gives the mic back, so the browser's recording dot goes away. */
  function releaseMic() {
    stopLevel()
    mic.current?.getTracks().forEach((t) => t.stop())
    mic.current = null
  }

  const stopHold = React.useCallback(async () => {
    if (!clip.current) {
      releaseEarly.current = true
      return
    }
    const c = clip.current
    clip.current = null
    latched.current = false
    setRecording(false)
    stopMeter()
    micTone(false)
    if (!c) return
    const overlapped = barged.current
    barged.current = false
    await heardAudio(await c.stop(), overlapped, true)
  }, [heardAudio])

  React.useEffect(() => {
    stopRef.current = stopHold
  }, [stopHold])

  /** Hands-free's mute (Gemini Live's pattern): the detector stops listening, the mic and the mode stay. */
  const pauseHandsFree = React.useCallback(async (why: "you" | "idle" = "you") => {
    if (!vad.current) return
    await vad.current.pause()
    heardVoice(null)
    stopLevel()
    setHfPaused(why)
  }, [])
  const resumeHandsFree = React.useCallback(async () => {
    if (!vad.current) return
    setMicError(null)
    await vad.current.resume()
    lastVoiceAt.current = Date.now()
    if (mic.current) startLevel(mic.current)
    setHfPaused(null)
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [])

  // ten quiet minutes: hands-free pauses itself, so a forgotten open mic doesn't keep listening
  /** The mic button: a tap opens the mic until the next tap (or a pause); holding it is push-to-talk. */
  const press = React.useCallback(() => {
    setMicError(null)
    if (handsFreeOn) {  // hands-free: the mic button is mute/unmute, never a second recorder
      skipRelease.current = true
      void (hfPaused ? resumeHandsFree() : pauseHandsFree("you"))
      return
    }
    if (clip.current && latched.current) {
      skipRelease.current = true
      void stopHold()
      return
    }
    skipRelease.current = false
    latched.current = false
    pressedAt.current = Date.now()
    void startHold()
  }, [startHold, stopHold, handsFreeOn, hfPaused, pauseHandsFree, resumeHandsFree])

  const release = React.useCallback(() => {
    if (skipRelease.current) {
      skipRelease.current = false
      return
    }
    if (Date.now() - pressedAt.current < TAP_MS) {
      latched.current = true // a tap: keep listening
      return
    }
    if (!latched.current) void stopHold()
  }, [stopHold])

  /** Keyboard: Enter or Space opens the mic, the same key again closes it. */
  const toggle = React.useCallback(() => {
    if (handsFreeOn) return void (hfPaused ? resumeHandsFree() : pauseHandsFree("you"))
    if (clip.current) return void stopHold()
    latched.current = true
    pressedAt.current = 0
    void startHold()
  }, [startHold, stopHold, handsFreeOn, hfPaused, pauseHandsFree, resumeHandsFree])

  const onLevel = React.useCallback((f: (l: number) => void) => {
    levelSubs.current.add(f)
    return () => void levelSubs.current.delete(f)
  }, [])

  const micState: MicState = micError
    ? "error"
    : recording
      ? "listening"
      : hearing
        ? "transcribing"
        : asking
          ? "asking"
          : pressing
            ? "preparing"
            : "idle"

  const setHandsFree = React.useCallback(
    async (on: boolean) => {
      setMicError(null)
      await vad.current?.stop()
      vad.current = null
      setHandsFreeOn(false)
      setHfPaused(null)
      heardVoice(null)
      if (!on) {
        releaseMic()
        return savePrefs({ voice_mode: "hold" })
      }
      let stream: MediaStream
      warmVoice()
      try {
        await load()
        stream = await ensureMic()
      } catch (e) {
        setMicError(micMessage(e)) // shown in the strip: a blocked mic is never silent
        return
      }
      const settings = stream.getAudioTracks()[0]?.getSettings() as MediaTrackSettings & { echoCancellation?: boolean }
      if (!settings?.echoCancellation) {
        setEcho(false)
        return savePrefs({ voice_mode: "hold" })
      }
      overlappedRef.current = false
      try {
        vad.current = await startHandsFree({
          stream,
          silenceMs: cfg?.silence_ms ?? 700,
          onEarly: () => {
            const at = Date.now()
            lastVoiceAt.current = at
            heardVoice(at)
            // barge-in only once the sound has lasted BARGE_MIN_MS: a cough or an echo blip doesn't cut it off
            if (bargeTimer.current) window.clearTimeout(bargeTimer.current)
            bargeTimer.current = window.setTimeout(() => {
              bargeTimer.current = null
              if (voiceSinceRef.current !== at || !player.current?.playing) return
              overlappedRef.current = true
              const spoken = player.current.played
              player.current.stop()
              bargeRef.current?.(spoken)
            }, BARGE_MIN_MS)
          },
          onStart: () => voicingRef.current?.("start"), // the student is talking: a waiting draft waits for them
          onMisfire: () => {
            heardVoice(null)
            voicingRef.current?.("misfire")
          },
          onClip: (audio) => {
            heardVoice(null)
            voicingRef.current?.("stop")
            const o = overlappedRef.current
            overlappedRef.current = false
            void heardAudio(audio, o)
          },
        })
      } catch (e) {
        setError((e as Error).message)
        setMicError("MIC_FAILED")
        return
      }
      lastVoiceAt.current = Date.now()
      startLevel(stream)
      setHandsFreeOn(true)
      await savePrefs({ voice_mode: "hands_free" })
    },
    // eslint-disable-next-line react-hooks/exhaustive-deps
    [cfg, ensureMic, heardAudio, load, savePrefs, warmVoice]
  )

  React.useEffect(() => {
    if (!handsFreeOn || hfPaused) return
    const t = window.setInterval(() => {
      if (shouldIdlePause({ lastVoiceAt: lastVoiceAt.current, now: Date.now(), busy: !!player.current?.playing }))
        void pauseHandsFree("idle")
    }, 15_000)
    return () => window.clearInterval(t)
  }, [handsFreeOn, hfPaused, pauseHandsFree])

  /** `asked`: the student tapped to hear this one line, so it plays even with speech off. */
  const speak = React.useCallback(
    (lines: Line[], asked = false) => {
      if (!voiceOk || !(prefs?.speech_on || asked) || !cfg) return
      if (browserVoice(cfg.tts)) {
        // the voice loads on the first line, never at page load (§5.12); if it can't, the answers stay captions
        loadVoice(cfg, setProgress)
          .catch(() => setVoiceOk(false))
          .finally(() => setProgress(null))
      }
      getPlayer().enqueue(lines)
    },
    [cfg, getPlayer, prefs, voiceOk]
  )

  const stopTalking = React.useCallback(() => player.current?.stop(), [])

  React.useEffect(
    () => () => {
      void vad.current?.stop()
      meterStop.current?.()
      levelStop.current?.()
      if (bargeTimer.current) window.clearTimeout(bargeTimer.current)
      mic.current?.getTracks().forEach((t) => t.stop())
      player.current?.stop()
    },
    []
  )

  return {
    cfg,
    prefs,
    available,
    on: available && !!prefs?.speech_on,
    voiceUp: voiceOk,
    missed,
    handsFree: handsFreeOn,
    voiceSince, // hands-free: the detector hears a sound now, since when (2026-11-30)
    handsFreePaused: hfPaused,
    pauseHandsFree,
    resumeHandsFree,
    loaded,
    progress,
    recording,
    hearing,
    playing,
    echo,
    error,
    load,
    savePrefs,
    startHold,
    stopHold,
    press,
    release,
    toggle,
    onLevel,
    micState,
    micError,
    startedAt,
    setHandsFree,
    speak,
    reflexOnSend,
    stopTalking,
    unlock: () => getPlayer().unlock(), // call from a tap: browsers play no sound before one
    playedLines: () => player.current?.played ?? 0,
  }
}
