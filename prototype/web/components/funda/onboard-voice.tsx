"use client"

// Onboarding by voice (2026-11-30). One voice for the whole of /start: the step's line is spoken when the step
// appears (once the student chose "Talk me through it"), and anything they say acts on what they see
// (lib/speech/onboard-voice.ts). The bar sits at the bottom: the mic, hands-free, what was heard, what it did, and
// two or three things to try. Steps speak server lines by reference through useOnboardVoice().say.

import * as React from "react"

import { Button } from "@/components/ui/button"
import { ToggleGroup, ToggleGroupItem } from "@/components/ui/toggle-group"
import { MicButton, MicStatus } from "@/components/funda/mic-button"
import { COPY, SPOKEN_KEYS } from "@/lib/copy"
import { hints, interpret, type Target } from "@/lib/speech/onboard-voice"
import { useSpokenDraft } from "@/lib/speech/use-draft"
import { localPrefs, useSpeech } from "@/lib/speech/use-speech"

const V = COPY.guide.voice
const GUIDE_STEPS = ["goals", "sharpen", "time"] // the steps whose free words the guide can read (api/onboarding.py)

type Ctx = {
  speech: ReturnType<typeof useSpeech>
  /** Speak lines by reference (tpl:… or onb:…) if the student wants speech. */
  say: (refs: string[]) => void
  /** Free words for the guide on this step: the Guide component reads them back. */
  guideText: { text: string; n: number } | null
}
const OnboardVoiceContext = React.createContext<Ctx | null>(null)
export const useOnboardVoice = () => React.useContext(OnboardVoiceContext)

/** The step's controls, read from the page: what the student can see is what they can say. */
function voiceTargets(root: HTMLElement): { targets: Target[]; els: Map<string, HTMLElement> } {
  const els = new Map<string, HTMLElement>()
  const targets: Target[] = []
  const found = root.querySelectorAll<HTMLElement>(
    'button, [role="radio"], [role="checkbox"], input[type="text"], input[type="number"], input:not([type])'
  )
  let i = 0
  for (const el of found) {
    if (el.closest("[data-voice-skip]")) continue
    if (!el.getClientRects().length) continue // not on screen
    const role = el.getAttribute("role")
    if (el.tagName === "BUTTON" && (el.closest('[role="radio"]') || el.closest('[role="checkbox"]')) && !role) continue
    const id = `v${i++}` // fresh every scan: an id kept on an element from an earlier step would collide
    const input = el.tagName === "INPUT"
    const kind: Target["kind"] = input ? "input" : role === "radio" ? "option" : role === "checkbox" ? "check"
      : el.hasAttribute("aria-pressed") || el.closest('[data-slot="toggle-group"]') ? "option" : "button"
    const labelEl = el.closest("label") ?? (el.id ? root.querySelector(`label[for="${CSS.escape(el.id)}"]`) : null)
    // innerText, not textContent: a title and its description are separate lines, not one run-together word
    const text = (x: Element | null | undefined) => (x as HTMLElement | null)?.innerText ?? x?.textContent ?? null
    let label = el.dataset.voice ?? (input || role ? text(labelEl) : null) ?? el.getAttribute("aria-label")
      ?? text(el) ?? ""
    const group = (el.closest("[data-voice-group]") as HTMLElement | null)?.dataset.voiceGroup
    if (group) label = `${group} ${label}`
    const checked = el.getAttribute("aria-checked") === "true" || el.getAttribute("aria-pressed") === "true" ||
      el.hasAttribute("data-checked") || el.hasAttribute("data-pressed")
    targets.push({
      id,
      label: label.replace(/\s+/g, " ").trim(),
      kind,
      role: (el.dataset.voiceRole as Target["role"]) ?? undefined,
      checked,
      disabled: (el as HTMLButtonElement).disabled || el.getAttribute("aria-disabled") === "true",
    })
    els.set(id, el)
  }
  return { targets, els }
}

function flash(el: HTMLElement) {
  el.setAttribute("data-ai-focus", "")
  window.setTimeout(() => el.removeAttribute("data-ai-focus"), 1200)
}

/** Set a React-controlled input's value the way typing would. */
function fill(el: HTMLInputElement, value: string) {
  const set = Object.getOwnPropertyDescriptor(HTMLInputElement.prototype, "value")?.set
  set?.call(el, value)
  el.dispatchEvent(new Event("input", { bubbles: true }))
}

export function OnboardVoice({ step, children }: { step: string; children: React.ReactNode }) {
  const root = React.useRef<HTMLDivElement>(null)
  const [heard, setHeard] = React.useState("")
  const [guideText, setGuideText] = React.useState<{ text: string; n: number } | null>(null)
  const misses = React.useRef(0)
  const justOn = React.useRef(false) // "Talk me through it" was just tapped: say hello before the step's line
  const stepRef = React.useRef(step)
  // what voice just did, kept with its step so a new step starts clean
  const [note, setNote] = React.useState<{ step: string; did?: string | null; which?: string[] | null }>({ step })
  const did = note.step === step ? note.did ?? null : null
  const which = note.step === step ? note.which ?? null : null
  const setDid = React.useCallback((d: string | null) => setNote({ step: stepRef.current, did: d }), [])
  const setWhich = React.useCallback((w: string[] | null) => setNote({ step: stepRef.current, which: w }), [])
  const actRef = React.useRef<(t: string) => void>(() => {})

  const draft = useSpokenDraft({
    setText: setHeard,
    onSend: React.useCallback((t: string) => actRef.current(t), []),
    holdMs: 500, // a held answer acts soon after release: these are short commands
    decisionWaiting: true, // every step waits for a short answer: "next" goes quickly
    // the hands-free wait setting: kept in this browser before a student exists; a change re-renders through prefs
    patience: localPrefs().voice_patience ?? "normal",
  })
  const speech = useSpeech(null, draft.onHeard, undefined, draft.onVoicing)


  const speaking = !!speech.prefs?.speech_on
  const say = React.useCallback(
    (refs: string[]) => {
      if (!speaking || !refs.length) return
      // what's said now replaces what was still being said: the student has moved on (answered, picked, went next)
      speech.stopTalking()
      speech.speak(refs.map((ref) => ({ ref, sid: null })))
    },
    [speaking, speech]
  )
  const sayTpl = React.useCallback((key: string) => say([`tpl:${key}`]), [say])

  // the step's line, spoken as the step appears
  const stepKey = `guide.${step === "meet" ? "consent" : step}`
  React.useEffect(() => {
    stepRef.current = step
    misses.current = 0
    if (speaking && (SPOKEN_KEYS as readonly string[]).includes(stepKey)) {
      say(justOn.current ? ["tpl:onb.talk", `tpl:${stepKey}`] : [`tpl:${stepKey}`])
      justOn.current = false
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [step, speaking])

  // the model is ready before the first press, once speech is wanted
  React.useEffect(() => {
    if (speaking && speech.available && !speech.loaded) void speech.load()
  }, [speaking, speech])

  React.useEffect(() => {
    actRef.current = (text: string) => {
      draft.done()
      const el = root.current
      if (!el) return
      const { targets, els } = voiceTargets(el)
      const a = interpret(text, stepRef.current, targets, GUIDE_STEPS)
      setWhich(null)
      if (a.do === "click") {
        misses.current = 0
        for (const t of a.targets) {
          const e = els.get(t.id)
          if (!e) continue
          flash(e)
          e.click()
        }
        const names = a.targets.map((t) => t.label.slice(0, 48)).join(", ")
        setDid(a.why === "next" || a.why === "back" ? null : `${V.picked}: ${names}`)
        if (a.why === "picked") sayTpl("onb.picked")
        if (a.why === "consent") sayTpl("onb.agreed")
      } else if (a.do === "fill") {
        misses.current = 0
        const e = els.get(a.target.id) as HTMLInputElement | undefined
        if (e) {
          fill(e, a.value)
          flash(e)
        }
        setDid(`${V.filled}: ${a.value}`)
        sayTpl("onb.filled")
      } else if (a.do === "which") {
        a.targets.forEach((t) => els.get(t.id) && flash(els.get(t.id) as HTMLElement))
        setWhich(a.targets.map((t) => t.label.slice(0, 48)))
        sayTpl("onb.which")
      } else if (a.do === "repeat") {
        sayTpl(stepKey)
      } else if (a.do === "stop") {
        speech.stopTalking()
      } else if (a.do === "help") {
        sayTpl("onb.help")
      } else if (a.do === "guide") {
        misses.current = 0
        setGuideText({ text: a.text, n: Date.now() })
      } else {
        misses.current += 1
        setDid(V.noMatch)
        sayTpl(misses.current >= 2 ? "onb.no_match_again" : "onb.no_match")
      }
    }
  }, [draft, sayTpl, speech, stepKey, setDid, setWhich])

  // e2e/onboarding-voice.mjs walks the steps by injecting transcripts, through the same draft a real one takes. Only
  // with this browser's own flag set; it can do nothing a click can't.
  React.useEffect(() => {
    if (window.localStorage.getItem("funda.e2e.voice") !== "1") return
    const w = window as unknown as { __fundaHeard?: (t: string) => void }
    w.__fundaHeard = (t: string) => draft.onHeard({ text: t, overlapped: false, handsFree: false })
    return () => void delete w.__fundaHeard
  }, [draft])

  const ctx = React.useMemo<Ctx>(() => ({ speech, say, guideText }), [speech, say, guideText])
  const showBar = speech.available && step !== "reveal" && step !== "finish"
  return (
    <OnboardVoiceContext.Provider value={ctx}>
      <div ref={root} className="flex flex-col gap-6" data-voice-root>
        {children}
      </div>
      {showBar && (
        <div
          data-voice-skip
          className="sticky bottom-3 z-10 mt-2 flex flex-col gap-2 rounded-xl border bg-popover/95 p-3 shadow-md backdrop-blur"
          role="region"
          aria-label={V.bar}
        >
          {!speech.prefs?.speech_chosen ? (
            <div className="flex flex-wrap items-center gap-2 text-sm">
              <span className="flex-1">{V.offer}</span>
              <Button
                size="sm"
                onClick={() => {
                  speech.unlock() // this tap is the one browsers need before any sound
                  justOn.current = true
                  void speech.savePrefs({ speech_on: true }) // the step's line follows, once speech is on
                  void speech.load()
                }}
              >
                {V.talk}
              </Button>
              <Button size="sm" variant="ghost" onClick={() => void speech.savePrefs({ speech_on: false })}>
                {V.read}
              </Button>
            </div>
          ) : (
            <>
              <div className="flex items-center gap-2">
                <MicButton speech={speech} size="sm" />
                <div className="min-w-0 flex-1 text-sm" aria-live="polite">
                  {heard ? (
                    <p className="truncate">
                      <span className="text-muted-foreground">{V.heard}: </span>“{heard}”
                    </p>
                  ) : (
                    <p className="truncate text-muted-foreground">
                      {V.tryAs}: {hints(step).map((h) => `“${h}”`).join(", ")}
                    </p>
                  )}
                  {which ? (
                    <p className="truncate text-xs">{V.which} {which.join(" · ")}</p>
                  ) : did ? (
                    <p className="truncate text-xs text-muted-foreground">{did}</p>
                  ) : null}
                </div>
                <label className="flex shrink-0 items-center gap-1 text-xs text-muted-foreground">
                  <input type="checkbox" checked={speech.handsFree} onChange={(e) => void speech.setHandsFree(e.target.checked)} />
                  {COPY.speech.handsFree}
                </label>
              </div>
              {draft.sending && (
                <div className="h-0.5 overflow-hidden rounded bg-muted" aria-hidden>
                  <div
                    key={draft.sending.key}
                    className="h-full bg-primary motion-safe:animate-[funda-countdown_linear_forwards] [animation-direction:reverse]"
                    style={{ animationDuration: `${draft.sending.ms}ms`, width: "100%" }}
                  />
                </div>
              )}
              {speech.handsFree && (
                <span className="flex items-center gap-2 text-xs text-muted-foreground">
                  <span id="onb-patience">{COPY.speech.patience.label}</span>
                  <ToggleGroup
                    aria-labelledby="onb-patience"
                    variant="outline"
                    size="sm"
                    spacing={0}
                    value={[speech.prefs?.voice_patience ?? "normal"]}
                    onValueChange={(v: string[]) => {
                      const next = v[0]
                      if (next === "quick" || next === "normal" || next === "patient") void speech.savePrefs({ voice_patience: next })
                    }}
                  >
                    {(["quick", "normal", "patient"] as const).map((k) => (
                      <ToggleGroupItem key={k} value={k} className="h-6 px-2 text-xs">
                        {COPY.speech.patience[k]}
                      </ToggleGroupItem>
                    ))}
                  </ToggleGroup>
                </span>
              )}
              <MicStatus speech={speech} />
              {speech.echo === false && <p className="text-xs text-muted-foreground">{COPY.speech.handsFreeUnavailable}</p>}
            </>
          )}
        </div>
      )}
    </OnboardVoiceContext.Provider>
  )
}
