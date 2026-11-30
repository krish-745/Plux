"use client"

// The spoken draft (2026-11-30), shared by the Professor dock and onboarding. Each transcribed segment is appended,
// never replacing what came before, and the draft goes only after a wait that depends on how the words end
// (endpoint.ts): a thinking pause doesn't send half a sentence. Talking again stops the wait; touching the text
// stops it for good (the student sends it themselves). In hands-free the wait starts only when nobody is talking
// and no segment is still being transcribed: a slow model can finish the first half after the second half began.

import * as React from "react"

import { appendSegment, endWait, isDiscard, STUCK_TALKING_MS, type Patience } from "@/lib/speech/endpoint"
import type { Heard, Voicing } from "@/lib/speech/use-speech"

export type SpokenDraft = ReturnType<typeof useSpokenDraft>

export function useSpokenDraft(opts: {
  setText: (t: string) => void // the visible text box (or transcript line)
  onSend: (text: string, overlapped: boolean) => void
  holdMs?: number // hold-to-talk and tap: release means done, but the words show this long first
  decisionWaiting?: boolean // a card waits for a short yes/no, so a bare command goes quickly
  patience?: Patience
}) {
  const { setText } = opts
  const sendRef = React.useRef(opts.onSend)
  const holdMs = opts.holdMs ?? 1200
  React.useEffect(() => {
    sendRef.current = opts.onSend
  }, [opts.onSend])

  const [sending, setSending] = React.useState<{ key: number; ms: number } | null>(null)
  const [held, setHeld] = React.useState(false)
  const timer = React.useRef<number | null>(null)
  const text = React.useRef("") // the draft, updated at once (state lags a render)
  const spoken = React.useRef(false) // the box holds a spoken draft
  const heldRef = React.useRef(false)
  const overlapped = React.useRef(false)
  const talking = React.useRef(false) // hands-free: the student is mid-segment
  const inFlight = React.useRef(0) // hands-free: segments ended but not transcribed yet
  const stuck = React.useRef<number | null>(null) // hands-free: speech began and never ended (STUCK_TALKING_MS)
  const decisionWaiting = React.useRef(false)
  const patience = React.useRef<Patience>("normal")
  React.useEffect(() => {
    decisionWaiting.current = !!opts.decisionWaiting
    patience.current = opts.patience ?? "normal"
  }, [opts.decisionWaiting, opts.patience])

  const stop = React.useCallback(() => {
    if (timer.current) window.clearTimeout(timer.current)
    timer.current = null
    setSending(null)
  }, [])
  const unstick = () => {
    if (stuck.current) window.clearTimeout(stuck.current)
    stuck.current = null
  }

  /** The draft is done (sent, or thrown away): back to empty. Doesn't touch the text box. */
  const done = React.useCallback(() => {
    stop()
    spoken.current = false
    heldRef.current = false
    setHeld(false)
    text.current = ""
    talking.current = false
    inFlight.current = 0
    unstick()
  }, [stop])

  /** Throw the spoken draft away unsent (Esc, or "cancel" said after some words). */
  const clear = React.useCallback(() => {
    done()
    setText("")
  }, [done, setText])

  /** The student took the draft over (tapped or typed in it): no auto-send. */
  const hold = React.useCallback(() => {
    if (!spoken.current) return
    stop()
    heldRef.current = true
    setHeld(true)
  }, [stop])

  const schedule = React.useCallback(
    (ms: number) => {
      stop()
      if (heldRef.current || !spoken.current || !text.current.trim()) return
      if (talking.current || inFlight.current > 0) return // more words are coming: the last of them schedules it
      setSending({ key: Date.now(), ms })
      timer.current = window.setTimeout(() => {
        timer.current = null
        setSending(null)
        const t = text.current
        const o = overlapped.current
        overlapped.current = false
        if (t.trim()) sendRef.current(t, o)
      }, ms)
    },
    [stop]
  )

  const wait = () => endWait(text.current, { decisionWaiting: decisionWaiting.current, patience: patience.current })

  /** useSpeech's onHeard. */
  const onHeard = React.useCallback(
    (h: Heard) => {
      if (h.handsFree) inFlight.current = Math.max(0, inFlight.current - 1)
      overlapped.current ||= h.overlapped
      if (spoken.current && text.current.trim() && isDiscard(h.text)) return clear()
      const next = appendSegment(text.current, h.text)
      spoken.current = true
      text.current = next
      setText(next)
      schedule(h.handsFree ? wait() : holdMs)
    },
    [clear, schedule, setText, holdMs]
  )

  /** useSpeech's onVoicing. */
  const onVoicing = React.useCallback(
    (v: Voicing) => {
      if (v === "press") {
        // the button: release means done, so no segments are pending; a second press adds to the draft
        talking.current = false
        inFlight.current = 0
        stop()
        return
      }
      if (v === "start") {
        talking.current = true
        stop() // still talking: wait for the rest
        unstick()
        // the detector never says it ended: hold the draft for the student, never send half a sentence
        stuck.current = window.setTimeout(() => {
          stuck.current = null
          if (!talking.current) return
          talking.current = false
          hold()
        }, STUCK_TALKING_MS)
        return
      }
      if (v === "stop") {
        talking.current = false
        inFlight.current += 1
        unstick()
        return
      }
      if (v === "misfire") {
        talking.current = false
        unstick()
      }
      if (v === "empty") inFlight.current = Math.max(0, inFlight.current - 1)
      if (spoken.current && !timer.current) schedule(wait()) // that sound gave no words: the draft may go on
    },
    [schedule, stop, hold]
  )

  /** "Send now": the student doesn't want to wait for the countdown. */
  const sendNow = React.useCallback(() => {
    const t = text.current
    if (!t.trim()) return
    stop()
    const o = overlapped.current
    overlapped.current = false
    sendRef.current(t, o)
  }, [stop])

  /** The student typed: keep the draft in step, and stop any auto-send of a spoken draft. */
  const typed = React.useCallback(
    (t: string) => {
      hold()
      text.current = t
    },
    [hold]
  )

  return {
    sending,
    sendAt: sending ? sending.key + sending.ms : null, // when the draft goes, for the countdown
    sendNow,
    held,
    onHeard,
    onVoicing,
    hold,
    clear,
    done,
    typed,
    isSpoken: () => spoken.current,
  }
}
