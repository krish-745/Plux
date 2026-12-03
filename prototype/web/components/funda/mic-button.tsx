"use client"

// The mic, with every state visible on the button itself, as voice assistants and messaging apps do it: a tap opens
// it (red, pulsing with your voice, a timer, "tap to stop"), holding it is push-to-talk, and the steps before and after
// (getting speech ready, the browser's permission prompt, turning speech into text) each show their own state.

import * as React from "react"
import { MicIcon, MicOffIcon, PauseIcon, SquareIcon } from "lucide-react"

import { Button } from "@/components/ui/button"
import { Spinner } from "@/components/ui/spinner"
import { COPY } from "@/lib/copy"
import type { HandsFreeView } from "@/lib/speech/hands-free-state"
import type { MicState } from "@/lib/speech/use-speech"
import { cn } from "@/lib/utils"

const C = COPY.mic

type SpeechLike = {
  micState: MicState
  micError: string | null
  loaded: boolean
  progress: number | null
  startedAt: number | null
  press: () => void
  release: () => void
  toggle: () => void
  onLevel: (f: (l: number) => void) => () => void
  handsFree?: boolean
  handsFreePaused?: "you" | "idle" | null
}

/** The button, sized for the dock (`lg`) or a form row (`sm`). */
export function MicButton({ speech, size = "lg" }: { speech: SpeechLike; size?: "lg" | "sm" }) {
  const s = speech.micState
  const ring = React.useRef<HTMLSpanElement>(null)
  React.useEffect(
    () =>
      speech.onLevel((l) => {
        if (ring.current) ring.current.style.setProperty("--lvl", String(l))
      }),
    [speech]
  )
  // hands-free: the button is mute/unmute (Gemini Live's pattern), never a second recorder
  const hf = !!speech.handsFree
  const hfPaused = hf && !!speech.handsFreePaused
  const L = COPY.speech.live
  const label = hf
    ? hfPaused ? L.resumeLabel : L.pauseLabel
    : s === "listening" ? C.stopLabel : s === "transcribing" ? C.transcribing : s === "preparing" ? C.preparing : C.label
  return (
    <span className="relative inline-flex">
      {s === "listening" && (
        <span
          ref={ring}
          aria-hidden
          style={{ "--lvl": 0 } as React.CSSProperties}
          className="pointer-events-none absolute inset-0 rounded-full bg-destructive/30 transition-transform duration-75 [transform:scale(calc(1+var(--lvl)*0.7))] motion-reduce:hidden"
        />
      )}
      <Button
        type="button"
        size={size === "lg" ? "icon-lg" : "icon-sm"}
        variant={s === "listening" ? "destructive" : "outline"}
        aria-label={label}
        aria-pressed={hf ? !hfPaused : s === "listening"}
        title={label}
        data-state={hf ? (hfPaused ? "hf-paused" : "hf-on") : s}
        data-ready={speech.loaded ? "true" : "false"}
        disabled={!hf && s === "transcribing"}
        className={cn(
          "relative rounded-full",
          !hf && s === "listening" && "bg-destructive text-white hover:bg-destructive/90",
          hf && !hfPaused && "border-primary text-primary",
          s === "error" && "border-amber-500 text-amber-600"
        )}
        onPointerDown={(e) => {
          e.preventDefault()
          speech.press()
        }}
        onPointerUp={() => speech.release()}
        onPointerLeave={(e) => e.buttons && speech.release()}
        onKeyDown={(e) => {
          if (e.key !== " " && e.key !== "Enter") return
          e.preventDefault()
          if (!e.repeat) speech.toggle()
        }}
      >
        {hf ? (
          hfPaused ? <MicOffIcon /> : <PauseIcon />
        ) : s === "listening" ? (
          <SquareIcon className="fill-current" />
        ) : s === "preparing" || s === "asking" || s === "transcribing" ? (
          <Spinner />
        ) : s === "error" ? (
          <MicOffIcon />
        ) : (
          <MicIcon />
        )}
      </Button>
    </span>
  )
}

/** The strip above the input: what the mic is doing, in words, with live bars and a timer while it listens. */
export function MicStatus({ speech }: { speech: SpeechLike }) {
  const s = speech.micState
  const bars = React.useRef<HTMLSpanElement>(null)
  const [now, setNow] = React.useState(() => Date.now())
  React.useEffect(() => {
    if (s !== "listening") return
    const t = window.setInterval(() => setNow(Date.now()), 250)
    return () => window.clearInterval(t)
  }, [s])
  React.useEffect(
    () =>
      speech.onLevel((l) => {
        const el = bars.current
        if (!el) return
        Array.from(el.children).forEach((b, i) => {
          const w = [0.6, 0.85, 1, 0.85, 0.6][i] ?? 1
          ;(b as HTMLElement).style.transform = `scaleY(${Math.max(0.15, Math.min(1, l * w * 1.6))})`
        })
      }),
    [speech]
  )
  if (s === "idle") return null
  const secs = speech.startedAt ? Math.max(0, Math.floor((now - speech.startedAt) / 1000)) : 0
  return (
    <div
      role="status"
      aria-live="polite"
      data-mic-status={s}
      className={cn(
        "flex items-center gap-2 rounded-md px-2.5 py-1.5 text-xs",
        s === "listening" ? "bg-destructive/10 text-destructive" : s === "error" ? "bg-amber-500/10 text-amber-700 dark:text-amber-400" : "bg-muted text-muted-foreground"
      )}
    >
      {s === "listening" && (
        <>
          <span className="relative flex size-2" aria-hidden>
            <span className="absolute inline-flex size-full rounded-full bg-destructive opacity-75 motion-safe:animate-ping" />
            <span className="relative inline-flex size-2 rounded-full bg-destructive" />
          </span>
          <span className="font-medium">{C.listening}</span>
          <span ref={bars} aria-hidden className="flex h-4 items-center gap-0.5">
            {[0, 1, 2, 3, 4].map((i) => (
              <span key={i} className="h-4 w-1 origin-center rounded-full bg-destructive transition-transform duration-75" style={{ transform: "scaleY(0.15)" }} />
            ))}
          </span>
          <span className="num ml-auto tabular-nums">
            {Math.floor(secs / 60)}:{String(secs % 60).padStart(2, "0")}
          </span>
          <span className="text-muted-foreground">{C.tapToStop}</span>
        </>
      )}
      {s === "preparing" && (
        <span>
          {C.preparing}
          {speech.progress !== null && ` ${Math.round(speech.progress * 100)}%`}
        </span>
      )}
      {s === "asking" && <span>{C.asking}</span>}
      {s === "transcribing" && (
        <>
          <Spinner className="size-3" /> <span>{C.transcribing}</span>
        </>
      )}
      {s === "error" && <span>{C.errors[speech.micError ?? "MIC_FAILED"] ?? C.errors.MIC_FAILED}</span>}
    </div>
  )
}

type HandsFreeSpeech = {
  onLevel: (f: (l: number) => void) => () => void
  stopTalking: () => void
  pauseHandsFree: (why?: "you" | "idle") => Promise<void>
  resumeHandsFree: () => Promise<void>
}

/** Hands-free's strip (2026-11-30): one named state at a time, so the student always knows whether it hears them,
 *  when it will send, and how to stop it. Level bars move with the voice while it listens; the state's name is read
 *  out to screen readers only when it changes, never per level. */
export function HandsFreeStatus({
  view,
  speech,
  onSendNow,
  onHold,
}: {
  view: HandsFreeView
  speech: HandsFreeSpeech
  onSendNow: () => void
  onHold: () => void
}) {
  const L = COPY.speech.live
  const bars = React.useRef<HTMLSpanElement>(null)
  const live = view.kind === "listening" || view.kind === "hearing"
  React.useEffect(
    () =>
      speech.onLevel((l) => {
        const el = bars.current
        if (!el) return
        Array.from(el.children).forEach((b, i) => {
          const w = [0.6, 0.85, 1, 0.85, 0.6][i] ?? 1
          ;(b as HTMLElement).style.transform = `scaleY(${Math.max(0.15, Math.min(1, l * w * 1.6))})`
        })
      }),
    [speech]
  )
  const [now, setNow] = React.useState(() => Date.now())
  React.useEffect(() => {
    if (view.kind !== "hearing") return
    const t = window.setInterval(() => setNow(Date.now()), 250)
    return () => window.clearInterval(t)
  }, [view.kind])
  if (view.kind === "off") return null
  const words =
    view.kind === "listening" ? L.listening
    : view.kind === "hearing" ? L.hearing
    : view.kind === "transcribing" ? L.transcribing
    : view.kind === "sending" ? L.sending(view.secondsLeft)
    : view.kind === "held" ? L.held
    : view.kind === "thinking" ? L.thinking
    : view.kind === "speaking" ? L.speaking
    : view.kind === "paused" ? (view.why === "idle" ? L.pausedIdle : L.paused)
    : (C.errors[view.code] ?? C.errors.MIC_FAILED)
  const secs = view.kind === "hearing" ? Math.max(0, Math.floor((now - view.since) / 1000)) : 0
  return (
    <div
      data-mic-status={view.kind === "error" ? "error" : `hf-${view.kind}`}
      className={cn(
        "flex flex-wrap items-center gap-2 rounded-md px-2.5 py-1.5 text-xs transition-colors duration-150",
        view.kind === "hearing" ? "bg-primary/15 text-primary"
        : live || view.kind === "speaking" ? "bg-primary/5 text-primary"
        : view.kind === "error" ? "bg-amber-500/10 text-amber-700 dark:text-amber-400"
        : "bg-muted text-muted-foreground"
      )}
    >
      <span className="relative flex size-2" aria-hidden>
        {live && <span className="absolute inline-flex size-full rounded-full bg-primary opacity-75 motion-safe:animate-ping" />}
        <span className={cn("relative inline-flex size-2 rounded-full", live || view.kind === "speaking" ? "bg-primary"
          : view.kind === "error" ? "bg-amber-500" : "bg-muted-foreground/50")} />
      </span>
      {/* the state's name: announced on change only (the bars and timer sit outside the live region) */}
      <span role="status" aria-live="polite" className="font-medium">{words}</span>
      {live && (
        <span ref={bars} aria-hidden className="flex h-4 items-center gap-0.5">
          {[0, 1, 2, 3, 4].map((i) => (
            <span key={i} className={cn("h-4 w-1 origin-center rounded-full transition-transform duration-75",
              view.kind === "hearing" ? "bg-primary" : "bg-primary/50")} style={{ transform: "scaleY(0.15)" }} />
          ))}
        </span>
      )}
      {view.kind === "hearing" && secs > 0 && (
        <span className="num tabular-nums" aria-hidden>{Math.floor(secs / 60)}:{String(secs % 60).padStart(2, "0")}</span>
      )}
      {view.kind === "sending" && <span className="text-muted-foreground">{L.sendingHint}</span>}
      {view.kind === "transcribing" && <Spinner className="size-3" />}
      <span className="ml-auto flex items-center gap-1">
        {view.kind === "sending" && (
          <>
            <Button size="sm" variant="ghost" className="h-6 px-2 text-xs" onClick={onHold}>{COPY.speech.draft.wait}</Button>
            <Button size="sm" className="h-6 px-2 text-xs" onClick={onSendNow}>{L.sendNow}</Button>
          </>
        )}
        {view.kind === "speaking" && (
          <Button size="sm" variant="ghost" className="h-6 px-2 text-xs" onClick={speech.stopTalking}>
            <SquareIcon /> {COPY.speech.stop}
          </Button>
        )}
        {view.kind === "paused" || view.kind === "error" ? (
          <Button size="sm" variant="outline" className="h-6 px-2 text-xs" onClick={() => void speech.resumeHandsFree()}>
            {L.resume}
          </Button>
        ) : (
          <Button size="sm" variant="ghost" className="h-6 px-2 text-xs" onClick={() => void speech.pauseHandsFree("you")}>
            {L.pause}
          </Button>
        )}
      </span>
    </div>
  )
}
