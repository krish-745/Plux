"use client"

import * as React from "react"

import { api, post } from "@/lib/api"
import {
  loadSpeech,
  manifestHas,
  openMic,
  recordClip,
  transcribe,
  type SpeechConfig,
  type SpeechPrefs,
} from "@/lib/speech/client"
import { Player, type Line } from "@/lib/speech/player"
import { startHandsFree, type HandsFree } from "@/lib/speech/vad"

export type Heard = { text: string; overlapped: boolean }

/** Speech for one student (Part 5 v3): hold-to-talk or hands-free in, the Professor's voice out. */
export function useSpeech(sid: string | null, onHeard: (h: Heard) => void, onBargeIn?: (spoken: number) => void) {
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
  const player = React.useRef<Player | null>(null)
  const mic = React.useRef<MediaStream | null>(null)
  const clip = React.useRef<ReturnType<typeof recordClip> | null>(null)
  const vad = React.useRef<HandsFree | null>(null)
  const heardRef = React.useRef(onHeard)
  const bargeRef = React.useRef(onBargeIn)
  const barged = React.useRef(false)
  const releaseEarly = React.useRef(false) // released while the model was still loading: stop as soon as it records
  React.useEffect(() => {
    heardRef.current = onHeard
    bargeRef.current = onBargeIn
  }, [onHeard, onBargeIn])

  React.useEffect(() => {
    let live = true
    api<SpeechConfig>("speech/config")
      .then(async (c) => {
        if (!live) return
        setCfg(c)
        setAvailable(c.enabled && !!c.stt.en && (c.fake || (await manifestHas(c.stt.en))))
      })
      .catch(() => {})
    if (sid)
      api<SpeechPrefs>(`students/${sid}/speech`)
        .then((p) => live && setPrefs(p))
        .catch(() => {})
    return () => {
      live = false
    }
  }, [sid])

  const getPlayer = React.useCallback(() => {
    if (!player.current) {
      player.current = new Player()
      player.current.onState = setPlaying
    }
    return player.current
  }, [])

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
      if (!sid) return
      setPrefs(await post<SpeechPrefs>(`students/${sid}/speech`, p))
    },
    [sid]
  )

  const ensureMic = React.useCallback(async () => {
    if (mic.current) return mic.current
    const m = await openMic()
    mic.current = m.stream
    setEcho(m.echo)
    return m.stream
  }, [])

  const heardAudio = React.useCallback(async (audio: Float32Array, overlapped: boolean) => {
    setHearing(true)
    try {
      const text = await transcribe(audio)
      if (text) heardRef.current({ text, overlapped })
    } catch (e) {
      setError((e as Error).message)
    } finally {
      setHearing(false)
    }
  }, [])

  const startHold = React.useCallback(async () => {
    getPlayer().unlock()
    if (getPlayer().playing) {
      barged.current = true
      const spoken = getPlayer().played
      getPlayer().stop()
      bargeRef.current?.(spoken)
    }
    releaseEarly.current = false
    await load()
    const stream = await ensureMic()
    clip.current = recordClip(stream)
    setRecording(true)
    if (releaseEarly.current) {  // released before recording began: end the clip right away
      releaseEarly.current = false
      const c = clip.current
      clip.current = null
      setRecording(false)
      void c.stop().then((audio) => heardAudio(audio, false))
    }
  }, [ensureMic, getPlayer, heardAudio, load])

  const stopHold = React.useCallback(async () => {
    if (!clip.current) {
      releaseEarly.current = true
      return
    }
    const c = clip.current
    clip.current = null
    setRecording(false)
    if (!c) return
    const overlapped = barged.current
    barged.current = false
    await heardAudio(await c.stop(), overlapped)
  }, [heardAudio])

  const setHandsFree = React.useCallback(
    async (on: boolean) => {
      await vad.current?.stop()
      vad.current = null
      setHandsFreeOn(false)
      if (!on) return savePrefs({ voice_mode: "hold" })
      await load()
      const stream = await ensureMic()
      const settings = stream.getAudioTracks()[0]?.getSettings() as MediaTrackSettings & { echoCancellation?: boolean }
      if (!settings?.echoCancellation) {
        setEcho(false)
        return savePrefs({ voice_mode: "hold" })
      }
      let overlapped = false
      vad.current = await startHandsFree({
        stream,
        silenceMs: cfg?.silence_ms ?? 700,
        onStart: () => {
          // barge-in: the student talks over the Professor, so it stops and remembers how far it got
          if (player.current?.playing) {
            overlapped = true
            const spoken = player.current.played
            player.current.stop()
            bargeRef.current?.(spoken)
          }
        },
        onClip: (audio) => {
          const o = overlapped
          overlapped = false
          void heardAudio(audio, o)
        },
      })
      setHandsFreeOn(true)
      await savePrefs({ voice_mode: "hands_free" })
    },
    [cfg, ensureMic, heardAudio, load, savePrefs]
  )

  const speak = React.useCallback(
    (lines: Line[]) => {
      if (!cfg?.tts.available || !prefs?.speech_on) return
      getPlayer().enqueue(lines)
    },
    [cfg, getPlayer, prefs]
  )

  const stopTalking = React.useCallback(() => player.current?.stop(), [])

  React.useEffect(
    () => () => {
      void vad.current?.stop()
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
    voiceUp: !!cfg?.tts.available,
    handsFree: handsFreeOn,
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
    setHandsFree,
    speak,
    stopTalking,
    playedLines: () => player.current?.played ?? 0,
  }
}
