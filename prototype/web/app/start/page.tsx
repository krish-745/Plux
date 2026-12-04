"use client"

import * as React from "react"
import Link from "next/link"
import { useRouter } from "next/navigation"
import {
  ArrowLeftIcon,
  ArrowRightIcon,
  CheckIcon,
  CircleDashedIcon,
  CircleHelpIcon,
  SparklesIcon,
  TriangleAlertIcon,
  Volume2Icon,
  XIcon,
} from "lucide-react"

import { Alert, AlertDescription, AlertTitle } from "@/components/ui/alert"
import { Badge } from "@/components/ui/badge"
import { Button } from "@/components/ui/button"
import { Card, CardContent, CardDescription, CardFooter, CardHeader, CardTitle } from "@/components/ui/card"
import { Checkbox } from "@/components/ui/checkbox"
import { Field, FieldContent, FieldDescription, FieldGroup, FieldLabel, FieldLegend, FieldSet, FieldTitle } from "@/components/ui/field"
import { Input } from "@/components/ui/input"
import { Progress } from "@/components/ui/progress"
import { RadioGroup, RadioGroupItem } from "@/components/ui/radio-group"
import { Spinner } from "@/components/ui/spinner"
import { ToggleGroup, ToggleGroupItem } from "@/components/ui/toggle-group"
import { Buddy } from "@/components/funda/buddy"
import { AnswerControl, answered, type AnswerValue } from "@/components/funda/answer-control"
import { OnboardVoice, useOnboardVoice } from "@/components/funda/onboard-voice"
import { SourceChips } from "@/components/funda/source-chip"
import { MathText } from "@/components/funda/math-text"
import { ErrorState, Loading } from "@/components/funda/states"
import { ReadyNextGroup } from "@/components/funda/ready-next"
import { COPY, SPOKEN_KEYS } from "@/lib/copy"
import { localPrefs } from "@/lib/speech/use-speech"
import { api, post, type Source } from "@/lib/api"
import { cn } from "@/lib/utils"

// Onboarding, Stage A (docs/product/systems.md 8.6). The server validates and saves every step with its source,
// chooses the check's questions and grades them; this page only asks and shows. A refresh resumes: the draft id
// is kept in this browser.

const KEY = "funda-onboarding-draft"

type GoalOpt = { id: string; name: string; mapped: boolean }
type Core = { code: string; name: string; semester: number; credits: number }
type Subject = { code: string; name: string; semester: number | null; core: boolean; checkable: boolean; questions: number }
type Options = {
  programmes: { name: string }[]
  programmes_note: string
  goals: GoalOpt[]
  mapped_goals: GoalOpt[]
  learn_by: { id: string; name: string }[]
  voices: { id: string; name: string }[]
  limits: { check_cap: number; subjects_checked: number; claims_max: number }
  past_cores?: Core[]
  subjects?: Subject[]
}
type Fact = { value: Record<string, unknown>; source: string }
type Draft = {
  id: string
  student_id: string | null
  facts: Record<string, Fact>
  reveal: Reveal | null
  check: { started: boolean; done: boolean; asked: number }
  next_step: string
}
type CheckSubject = { code: string; name: string; asked: number; done: boolean }
type CheckQ = {
  done: boolean
  say_refs?: string[] // the question and its options, for the voice (onb:…)
  subject?: { code: string; name: string }
  progress: { asked: number; cap: number; subjects: CheckSubject[] }
  question?: { item_id: string; format: string | null; text: string; stem: string | null; options: string[] | null; sources?: Source[] }
  summary?: Checked[]
}
type Checked = { code: string; name: string; asked: number; right: number; level: string; words: string; basis: string }
type Reveal = {
  student_id: string
  name: string
  goal: string
  goal_id: string
  wanted_goal: string | null
  other_goals: string[]
  checked: Checked[]
  skipped_check: boolean
  said: { code: string; name: string; level: string }[]
  assumed_passed: number
  not_passed: string[]
  plan: {
    version: number
    semesters: number
    this_semester: { code: string; name: string }[]
    first_step: { topic: string; minutes: number } | null
    week_minutes: number | null
  }
  later: string[]
}

const GOAL_LINES: Record<string, string> = {
  GOAL_SDE: "Build software: data structures, algorithms, systems and databases.",
  GOAL_AI: "Build with AI: the maths, machine learning and the models themselves.",
}
const LEVEL_WORDS: Record<string, { label: string; tone: string }> = {
  strong: { label: "Strong start", tone: "text-proof-proven" },
  mixed: { label: "Some of it there", tone: "text-proof-practising" },
  needs_work: { label: "Start from the basics", tone: "text-muted-foreground" },
}
// A picked choice must read at a glance, not only as a slightly darker fill.
const PICKED = "aria-pressed:border-primary aria-pressed:bg-primary aria-pressed:text-primary-foreground hover:aria-pressed:bg-primary/90"
const CLAIM_WORDS: Record<string, string> = { none: "Not yet", a_little: "A little", comfortable: "Comfortable" }

const patch = (id: string, step: string, value: unknown) =>
  api<{ next_step: string }>(`onboarding/${id}`, { method: "PATCH", body: { step, value } })

const noSubscribe = () => () => {}
function readStored() {
  try {
    return window.localStorage.getItem(KEY)
  } catch {
    return null
  }
}

// The draft id kept in this browser. undefined on the server render, so the first paint never guesses.
function useStored(): [string | null, (v: string | null) => void, boolean] {
  const stored = React.useSyncExternalStore(noSubscribe, readStored, () => undefined)
  const [override, setOverride] = React.useState<string | null | undefined>(undefined)
  const set = React.useCallback((x: string | null) => {
    setOverride(x)
    try {
      if (x) window.localStorage.setItem(KEY, x)
      else window.localStorage.removeItem(KEY)
    } catch {}
  }, [])
  const v = override !== undefined ? override : (stored ?? null)
  return [v, set, stored !== undefined]
}

export default function Start() {
  const [draftId, setDraftId, ready] = useStored()
  const [draft, setDraft] = React.useState<Draft | null>(null)
  const [loaded, setLoaded] = React.useState<{ key: string; opts: Options } | null>(null)
  const [step, setStep] = React.useState<string>("meet")
  const [error, setError] = React.useState<Error | null>(null)
  const [busy, setBusy] = React.useState(false)

  const load = React.useCallback(async (id: string) => {
    const d = await api<Draft>(`onboarding/${id}`)
    setDraft(d)
    return d
  }, [])

  // resume a draft kept in this browser, or start fresh
  React.useEffect(() => {
    if (!ready) return
    let live = true
    ;(async () => {
      try {
        if (draftId) {
          const d = await load(draftId).catch(() => null)
          if (!live) return
          if (d) {
            setStep(d.student_id ? "reveal" : d.next_step === "consent" ? "meet" : d.next_step)
            return
          }
          setDraftId(null)
        }
        setStep("meet")
      } catch (e) {
        if (live) setError(e as Error)
      }
    })()
    return () => {
      live = false
    }
  }, [ready, draftId, load, setDraftId])

  // 2026-11-30: the speech choice made here (kept in this browser) goes with the new student
  const carried = React.useRef(false)
  React.useEffect(() => {
    const sid = draft?.student_id
    if (!sid || carried.current) return
    carried.current = true
    const p = localPrefs()
    if (p.speech_chosen)
      void post(`students/${sid}/speech`, { speech_on: p.speech_on, voice_mode: p.voice_mode,
                                            voice_patience: p.voice_patience ?? "normal" }).catch(() => {})
  }, [draft?.student_id])

  const facts = draft?.facts ?? {}
  const semester = (facts.background?.value?.semester as number | undefined) ?? undefined
  const lead = (facts.goals?.value?.lead as string | undefined) ?? undefined
  const planGoal =
    (facts.sharpen?.value?.plan_goal as string | undefined) ?? (lead && lead !== "not_sure" ? lead : undefined)

  // Options depend on the semester and the goal. Until the ones for the current answers arrive, the steps that use
  // them wait, so Claims never shows the last goal's subjects (or none) with a live Continue.
  const programme = facts.background?.value?.programme as string | undefined
  const optsKey = `${semester ?? ""}|${planGoal ?? ""}|${programme ?? ""}`
  React.useEffect(() => {
    const q = new URLSearchParams()
    if (semester) q.set("semester", String(semester))
    if (programme) q.set("programme", programme)
    if (planGoal) q.set("goal_id", planGoal)
    let live = true
    api<Options>(`onboarding/options${q.size ? `?${q}` : ""}`)
      .then((o) => live && setLoaded({ key: optsKey, opts: o }))
      .catch((e) => live && setError(e as Error))
    return () => {
      live = false
    }
  }, [semester, planGoal, programme, optsKey])
  const opts = loaded?.key === optsKey ? loaded.opts : null
  const needsOpts = ["background", "goals", "sharpen", "claims", "check", "time", "voice"].includes(step)

  async function save(stepName: string, value: unknown) {
    setBusy(true)
    setError(null)
    try {
      let id = draftId
      if (!id) {
        id = (await post<{ id: string }>("onboarding")).id
        setDraftId(id)
      }
      const r = await patch(id, stepName, value)
      await load(id)
      setStep(r.next_step)
    } catch (e) {
      setError(e as Error)
    } finally {
      setBusy(false)
    }
  }

  const sequence = ["meet", "who", "background", "goals", ...(needsSharpen(facts) ? ["sharpen"] : []), "claims", "check", "time", "voice"]
  const at = Math.max(0, sequence.indexOf(step))
  const back = at > 0 && step !== "reveal" && step !== "finish" ? sequence[at - 1] : null

  if (!ready || (draftId && !draft && !error)) {
    return (
      <Shell>
        <Loading step="Picking up where you left off…" rows={2} />
      </Shell>
    )
  }

  return (
    <Shell>
      {step !== "reveal" && step !== "finish" && (
        <div className="flex flex-col gap-2">
          <div className="flex items-center justify-between text-sm text-muted-foreground">
            <span className="num">
              Step {at + 1} of {sequence.length}
            </span>
            <span>About 3 minutes</span>
          </div>
          <Progress value={((at + 1) / sequence.length) * 100} aria-label="Onboarding progress" />
        </div>
      )}

      {error && <ErrorState error={error} />}

      {needsOpts && !opts && !error && <Loading step="Getting the next question ready…" rows={2} />}

      <OnboardVoice step={step}>
      <div key={step} className="animate-in fade-in-0 slide-in-from-bottom-1 duration-200">
        {step === "meet" && <Meet busy={busy} onNext={() => save("consent", { adult: true, store_answers: true })} />}
        {step === "consent" && <Meet busy={busy} onNext={() => save("consent", { adult: true, store_answers: true })} />}
        {step === "who" && (
          <Who initial={(facts.who?.value?.name as string) ?? ""} busy={busy} onNext={(name) => save("who", { name })} />
        )}
        {step === "background" && opts && (
          <Background
            opts={opts}
            initial={facts.background?.value as { semester?: number; not_passed?: string[] } | undefined}
            busy={busy}
            onNext={(v) => save("background", v)}
          />
        )}
        {step === "goals" && opts && (
          <Goals
            opts={opts}
            initial={facts.goals?.value as { lead?: string; others?: string[] } | undefined}
            busy={busy}
            onNext={(v) => save("goals", v)}
          />
        )}
        {step === "sharpen" && opts && (
          <Sharpen opts={opts} lead={lead} busy={busy} onNext={(choice) => save("sharpen", { choice })} />
        )}
        {step === "claims" && opts && (
          <Claims
            opts={opts}
            planGoal={planGoal}
            passed={(facts.passed?.value as unknown as string[]) ?? []}
            initial={(facts.claims?.value?.levels as Record<string, string>) ?? {}}
            busy={busy}
            onNext={(levels) => save("claims", { levels })}
          />
        )}
        {step === "check" && draftId && opts && (
          <Check id={draftId} cap={opts.limits.check_cap} onDone={async () => {
            const d = await load(draftId)
            setStep(d.next_step)
          }} />
        )}
        {step === "time" && opts && (
          <TimeStep
            opts={opts}
            initial={facts.time?.value as { hours_per_week?: number; session_minutes?: number; learn_by?: string[] } | undefined}
            busy={busy}
            onNext={(v) => save("time", v)}
          />
        )}
        {step === "voice" && opts && (
          <Voice opts={opts} busy={busy} onNext={(voice) => save("voice", { voice })} />
        )}
        {step === "finish" && draftId && <Finish id={draftId} onDone={async () => { await load(draftId); setStep("reveal") }} />}
        {step === "reveal" && draft?.reveal && <RevealView r={draft.reveal} />}
      </div>

      {step !== "reveal" && step !== "finish" && (
        <Guide key={`g-${step}`} draftId={draftId} step={step} busy={busy} onAccept={(st, v) => save(st, v)} />
      )}

      {back && (
        <div>
          <Button variant="ghost" size="sm" onClick={() => setStep(back)} disabled={busy} data-voice-role="back">
            <ArrowLeftIcon data-icon="inline-start" />
            Back
          </Button>
        </div>
      )}
      </OnboardVoice>
    </Shell>
  )
}

function needsSharpen(facts: Record<string, Fact>) {
  const g = facts.goals?.value
  if (!g) return false
  return g.lead === "not_sure" || g.lead_mapped === false
}

function Shell({ children }: { children: React.ReactNode }) {
  return (
    <main className="mx-auto flex min-h-svh w-full max-w-2xl flex-col gap-6 px-4 py-10 sm:py-14">
      <header className="flex items-center justify-between">
        <Link href="/" className="font-heading text-lg font-semibold">
          Funda
        </Link>
        <span className="text-sm text-muted-foreground">Setting up your plan</span>
      </header>
      {children}
    </main>
  )
}

function Next({ busy, disabled, label = "Continue", type = "button", onClick }: {
  busy: boolean
  disabled?: boolean
  label?: string
  type?: "button" | "submit"
  onClick?: () => void
}) {
  return (
    <Button type={type} onClick={onClick} disabled={busy || disabled} data-voice-role="next">
      {busy ? <Spinner data-icon="inline-start" /> : null}
      {label}
      {!busy && <ArrowRightIcon data-icon="inline-end" />}
    </Button>
  )
}

function Meet({ busy, onNext }: { busy: boolean; onNext: () => void }) {
  const [adult, setAdult] = React.useState(false)
  const [keep, setKeep] = React.useState(false)
  return (
    <Card>
      <CardHeader>
        <CardTitle className="font-heading text-3xl text-balance">Let&apos;s build a plan from what you can do.</CardTitle>
        <CardDescription className="text-pretty">
          A few questions about your degree and your goal, then a short check on what you already know. Your plan
          starts from your answers, and you can change any of it later.
        </CardDescription>
      </CardHeader>
      <CardContent>
        <FieldGroup className="gap-3">
          <FieldLabel htmlFor="adult">
            <Field orientation="horizontal">
              <Checkbox id="adult" checked={adult} onCheckedChange={(c) => setAdult(!!c)} data-voice-role="consent" />
              <FieldContent>
                <FieldTitle className="font-normal">I&apos;m 18 or over</FieldTitle>
              </FieldContent>
            </Field>
          </FieldLabel>
          <FieldLabel htmlFor="keep">
            <Field orientation="horizontal">
              <Checkbox id="keep" checked={keep} onCheckedChange={(c) => setKeep(!!c)} data-voice-role="consent" />
              <FieldContent>
                <FieldTitle className="font-normal">Keep my answers so my plan can use them</FieldTitle>
                <FieldDescription>We only ask for a first name: no roll number or email.</FieldDescription>
              </FieldContent>
            </Field>
          </FieldLabel>
        </FieldGroup>
      </CardContent>
      <CardFooter className="justify-end">
        <Next busy={busy} disabled={!(adult && keep)} label="Start" onClick={onNext} />
      </CardFooter>
    </Card>
  )
}

function Who({ initial, busy, onNext }: { initial: string; busy: boolean; onNext: (name: string) => void }) {
  const [name, setName] = React.useState(initial)
  const bad = /[0-9@]/.test(name)
  return (
    <form
      onSubmit={(e) => {
        e.preventDefault()
        if (name.trim() && !bad) onNext(name.trim())
      }}
    >
      <Card>
        <CardHeader>
          <CardTitle className="font-heading text-2xl">What should we call you?</CardTitle>
        </CardHeader>
        <CardContent>
          <Field data-invalid={bad || undefined}>
            <FieldLabel htmlFor="name">First name or nickname</FieldLabel>
            <Input id="name" value={name} maxLength={40} autoFocus autoComplete="given-name" onChange={(e) => setName(e.target.value)} aria-invalid={bad || undefined} data-voice-role="name" />
            <FieldDescription>{bad ? "Just a name, please: no numbers and no email." : "Only you and your plan see it."}</FieldDescription>
          </Field>
        </CardContent>
        <CardFooter className="justify-end">
          <Next type="submit" busy={busy} disabled={!name.trim() || bad} />
        </CardFooter>
      </Card>
    </form>
  )
}

function Background({ opts, initial, busy, onNext }: {
  opts: Options
  initial?: { programme?: string; semester?: number; not_passed?: string[] }
  busy: boolean
  onNext: (v: { programme: string; semester: number; not_passed: string[] }) => void
}) {
  const [sem, setSem] = React.useState<number | undefined>(initial?.semester)
  const [notPassed, setNotPassed] = React.useState<string[]>(initial?.not_passed ?? [])
  const [cores, setCores] = React.useState<Core[] | null>(null)
  const [programme, setProgramme] = React.useState<string>(initial?.programme ?? opts.programmes[0]?.name ?? "")
  React.useEffect(() => {
    if (!sem) return
    let live = true
    setCores(null)
    api<Options>(`onboarding/options?semester=${sem}&programme=${encodeURIComponent(programme)}`).then(
      (o) => live && setCores(o.past_cores ?? []),
    )
    return () => {
      live = false
    }
  }, [sem, programme])
  const bySem = (cores ?? []).reduce<Record<number, Core[]>>((acc, c) => ((acc[c.semester] ??= []).push(c), acc), {})
  return (
    <Card>
      <CardHeader>
        <CardTitle className="font-heading text-2xl">Where are you in your degree?</CardTitle>
        <CardDescription>{opts.programmes_note}</CardDescription>
      </CardHeader>
      <CardContent className="flex flex-col gap-6">
        <FieldSet>
          <FieldLegend variant="label">Your programme</FieldLegend>
          <div className="flex flex-wrap gap-2">
            {opts.programmes.map((p) => (
              <Button
                key={p.name}
                type="button"
                variant={programme === p.name ? "default" : "outline"}
                aria-pressed={programme === p.name}
                onClick={() => {
                  if (p.name !== programme) setNotPassed([])  // another programme's courses
                  setProgramme(p.name)
                }}
              >
                {p.name.replace("B.Tech in ", "")}
              </Button>
            ))}
          </div>
        </FieldSet>
        <FieldSet>
          <FieldLegend variant="label">Which semester are you in now?</FieldLegend>
          <ToggleGroup
            variant="outline"
            value={sem ? [String(sem)] : []}
            onValueChange={(v: string[]) => {
              if (v[0]) {
                setSem(Number(v[0]))
                setNotPassed([])
              }
            }}
            className="flex-wrap"
          >
            {[1, 2, 3, 4, 5, 6, 7, 8].map((s) => (
              <ToggleGroupItem key={s} value={String(s)} aria-label={`Semester ${s}`} className={`${PICKED} num min-w-11`}>
                {s}
              </ToggleGroupItem>
            ))}
          </ToggleGroup>
        </FieldSet>
        {sem && sem > 1 && cores === null && <Loading step="Finding your earlier courses…" rows={1} />}
        {sem && sem > 1 && cores && cores.length > 0 && (
          <FieldSet>
            <FieldLegend variant="label">Courses from earlier semesters</FieldLegend>
            <FieldDescription>
              We&apos;ve ticked the core courses before semester {sem}. Untick any you haven&apos;t passed yet. You can
              add grades later.
            </FieldDescription>
            <div className="flex flex-col gap-4">
              {Object.entries(bySem).map(([s, list]) => (
                <div key={s} className="flex flex-col gap-2">
                  <p className="num text-xs font-medium text-muted-foreground">Semester {s}</p>
                  <FieldGroup className="gap-2">
                    {list.map((c) => (
                      <FieldLabel key={c.code} htmlFor={`core-${c.code}`}>
                        <Field orientation="horizontal">
                          <Checkbox
                            id={`core-${c.code}`}
                            checked={!notPassed.includes(c.code)}
                            onCheckedChange={(on) =>
                              setNotPassed((x) => (on ? x.filter((y) => y !== c.code) : [...x, c.code]))
                            }
                          />
                          <FieldContent>
                            <FieldTitle className="font-normal">
                              {c.name} <span className="num text-xs text-muted-foreground">{c.code}</span>
                            </FieldTitle>
                          </FieldContent>
                        </Field>
                      </FieldLabel>
                    ))}
                  </FieldGroup>
                </div>
              ))}
            </div>
          </FieldSet>
        )}
      </CardContent>
      <CardFooter className="justify-end">
        <Next busy={busy} disabled={!sem || (sem > 1 && cores === null)} onClick={() => sem && onNext({ programme, semester: sem, not_passed: notPassed })} />
      </CardFooter>
    </Card>
  )
}

function Goals({ opts, initial, busy, onNext }: {
  opts: Options
  initial?: { lead?: string; others?: string[] }
  busy: boolean
  onNext: (v: { lead: string; others: string[] }) => void
}) {
  const [lead, setLead] = React.useState<string>(initial?.lead ?? "")
  const [others, setOthers] = React.useState<string[]>(initial?.others ?? [])
  const mapped = opts.goals.filter((g) => g.mapped)
  const rest = opts.goals.filter((g) => !g.mapped)
  const row = (g: GoalOpt) => (
    <FieldLabel key={g.id} htmlFor={`goal-${g.id}`}>
      <Field orientation="horizontal">
        <RadioGroupItem value={g.id} id={`goal-${g.id}`} />
        <FieldContent>
          <FieldTitle>
            {g.name}
            {g.mapped ? <Badge variant="secondary">Planned in depth</Badge> : <Badge variant="outline">Basic plan for now</Badge>}
          </FieldTitle>
          {GOAL_LINES[g.id] && <FieldDescription>{GOAL_LINES[g.id]}</FieldDescription>}
        </FieldContent>
      </Field>
    </FieldLabel>
  )
  return (
    <Card>
      <CardHeader>
        <CardTitle className="font-heading text-2xl">What are you working toward?</CardTitle>
        <CardDescription>Pick the one that matters most now. You can switch later.</CardDescription>
      </CardHeader>
      <CardContent className="flex flex-col gap-6">
        <RadioGroup value={lead} onValueChange={(v) => { setLead(String(v)); setOthers((o) => o.filter((x) => x !== v)) }}>
          {mapped.map(row)}
          {rest.map(row)}
          <FieldLabel htmlFor="goal-not-sure">
            <Field orientation="horizontal">
              <RadioGroupItem value="not_sure" id="goal-not-sure" />
              <FieldContent>
                <FieldTitle>Not sure yet</FieldTitle>
                <FieldDescription>That&apos;s fine. One quick question next will help.</FieldDescription>
              </FieldContent>
            </Field>
          </FieldLabel>
        </RadioGroup>
        {lead && lead !== "not_sure" && (
          <FieldSet>
            <FieldLegend variant="label">Anything else you&apos;re curious about? (optional, up to 2)</FieldLegend>
            <div className="flex flex-wrap gap-2">
              {opts.goals.filter((g) => g.id !== lead).map((g) => {
                const on = others.includes(g.id)
                return (
                  <Button
                    key={g.id}
                    type="button"
                    size="sm"
                    variant={on ? "secondary" : "outline"}
                    aria-pressed={on}
                    disabled={!on && others.length >= 2}
                    onClick={() => setOthers((o) => (on ? o.filter((x) => x !== g.id) : [...o, g.id]))}
                  >
                    {on && <CheckIcon data-icon="inline-start" />}
                    {g.name}
                  </Button>
                )
              })}
            </div>
          </FieldSet>
        )}
      </CardContent>
      <CardFooter className="justify-end">
        <Next busy={busy} disabled={!lead} onClick={() => onNext({ lead, others })} />
      </CardFooter>
    </Card>
  )
}

function Sharpen({ opts, lead, busy, onNext }: { opts: Options; lead?: string; busy: boolean; onNext: (choice: string) => void }) {
  const [choice, setChoice] = React.useState("")
  const unsure = !lead || lead === "not_sure"
  const leadName = opts.goals.find((g) => g.id === lead)?.name
  return (
    <Card>
      <CardHeader>
        <CardTitle className="font-heading text-2xl text-balance">
          {unsure ? "Which of these sounds closer to you right now?" : `Funda can't plan ${leadName} in depth yet.`}
        </CardTitle>
        <CardDescription className="text-pretty">
          {unsure
            ? "Pick the closer one. You can switch any time, and everything you've shown carries over."
            : `Keep ${leadName} and your plan covers the courses your degree requires, and says what it can't cover. Or plan for a goal Funda covers today, and switch back later.`}
        </CardDescription>
      </CardHeader>
      <CardContent>
        <RadioGroup value={choice} onValueChange={(v) => setChoice(String(v))}>
          {opts.mapped_goals.map((g) => (
            <FieldLabel key={g.id} htmlFor={`sh-${g.id}`}>
              <Field orientation="horizontal">
                <RadioGroupItem value={g.id} id={`sh-${g.id}`} />
                <FieldContent>
                  <FieldTitle>{g.name}</FieldTitle>
                  {GOAL_LINES[g.id] && <FieldDescription>{GOAL_LINES[g.id]}</FieldDescription>}
                </FieldContent>
              </Field>
            </FieldLabel>
          ))}
          {!unsure && (
            <FieldLabel htmlFor="sh-keep">
              <Field orientation="horizontal">
                <RadioGroupItem value="keep" id="sh-keep" />
                <FieldContent>
                  <FieldTitle>Keep {leadName}</FieldTitle>
                  <FieldDescription>A basic plan from your degree&apos;s required courses.</FieldDescription>
                </FieldContent>
              </Field>
            </FieldLabel>
          )}
        </RadioGroup>
      </CardContent>
      <CardFooter className="justify-end">
        <Next busy={busy} disabled={!choice} onClick={() => onNext(choice)} />
      </CardFooter>
    </Card>
  )
}

function Claims({ opts, planGoal, passed, initial, busy, onNext }: {
  opts: Options
  planGoal?: string
  passed: string[]
  initial: Record<string, string>
  busy: boolean
  onNext: (levels: Record<string, string>) => void
}) {
  const [levels, setLevels] = React.useState<Record<string, string>>(initial)
  const subjects = opts.subjects ?? []
  const count = Object.keys(levels).length
  const max = opts.limits.claims_max
  if (!planGoal || subjects.length === 0) {
    return (
      <Card>
        <CardHeader>
          <CardTitle className="font-heading text-2xl">Nothing to check for this goal yet</CardTitle>
          <CardDescription>
            Your goal has no topic map yet, so there are no subjects to check. Your plan will start from your
            degree&apos;s required courses.
          </CardDescription>
        </CardHeader>
        <CardFooter className="justify-end">
          <Next busy={busy} onClick={() => onNext({})} />
        </CardFooter>
      </Card>
    )
  }
  return (
    <Card>
      <CardHeader>
        <CardTitle className="font-heading text-2xl text-balance">What have you already learned?</CardTitle>
        <CardDescription className="text-pretty">
          These subjects matter most for your goal. Mark the ones you&apos;ve learned, from class or on your own.
          Next comes a short check on up to {opts.limits.subjects_checked} of them, and your answers there count
          for more than these marks.
        </CardDescription>
      </CardHeader>
      <CardContent>
        <ul className="flex flex-col divide-y">
          {subjects.map((s) => {
            const done = passed.includes(s.code)
            return (
              <li key={s.code} className="flex flex-col gap-2 py-3 sm:flex-row sm:items-center sm:justify-between">
                <div className="min-w-0">
                  <p className="text-sm font-medium">{s.name}</p>
                  <p className="text-xs text-muted-foreground">
                    <span className="num">{s.code}</span>
                    {done && " · in your earlier courses"}
                    {!s.checkable && " · no quick check yet"}
                  </p>
                </div>
                {done ? (
                  <Badge variant="outline" className="self-start sm:self-auto">
                    <CircleDashedIcon data-icon="inline-start" />
                    {s.checkable ? "We'll check briefly" : "Counted as passed"}
                  </Badge>
                ) : (
                  <ToggleGroup
                    variant="outline"
                    size="sm"
                    value={[levels[s.code] ?? "none"]}
                    aria-label={`How well you know ${s.name}`}
                    data-voice-group={s.name}
                    onValueChange={(v: string[]) => {
                      const lv = v[0]
                      if (!lv) return
                      setLevels((x) => {
                        const n = { ...x }
                        if (lv === "none") delete n[s.code]
                        else n[s.code] = lv
                        return n
                      })
                    }}
                  >
                    {(["none", "a_little", "comfortable"] as const).map((lv) => (
                      <ToggleGroupItem
                        className={lv === "none" ? undefined : PICKED}
                        key={lv}
                        value={lv}
                        disabled={lv !== "none" && !levels[s.code] && count >= max}
                      >
                        {CLAIM_WORDS[lv]}
                      </ToggleGroupItem>
                    ))}
                  </ToggleGroup>
                )}
              </li>
            )
          })}
        </ul>
        {count >= max && <p className="mt-2 text-sm text-muted-foreground">That&apos;s {max}: the rest you can show as you go.</p>}
      </CardContent>
      <CardFooter className="justify-end">
        <Next busy={busy} label={count ? "Continue" : "None of these yet"} onClick={() => onNext(levels)} />
      </CardFooter>
    </Card>
  )
}

function Check({ id, cap, onDone }: { id: string; cap: number; onDone: () => void }) {
  const [started, setStarted] = React.useState(false)
  const [q, setQ] = React.useState<CheckQ | null>(null)
  const [value, setValue] = React.useState<AnswerValue>(undefined)
  const [result, setResult] = React.useState<{ correct: boolean; dont_know: boolean; answer: string | null } | null>(null)
  const [busy, setBusy] = React.useState(false)
  const [error, setError] = React.useState<Error | null>(null)
  const t0 = React.useRef(0)
  const say = useOnboardVoice()?.say

  const next = React.useCallback(async () => {
    setBusy(true)
    setError(null)
    try {
      const n = await post<CheckQ>(`onboarding/${id}/check/next`)
      setQ(n)
      if (n.say_refs?.length) say?.(n.say_refs) // "Which is fastest? A: …, B: …"
      setValue(undefined)
      setResult(null)
      t0.current = performance.now()
    } catch (e) {
      setError(e as Error)
    } finally {
      setBusy(false)
    }
  }, [id, say])

  async function answer(dontKnow: boolean) {
    if (!q?.question) return
    setBusy(true)
    setError(null)
    try {
      const r = await post<{ correct: boolean; dont_know: boolean; answer: string | null; say_refs?: string[] }>(`onboarding/${id}/check/answer`, {
        item_id: q.question.item_id,
        response: dontKnow ? null : value,
        dont_know: dontKnow,
        seconds: Math.round((performance.now() - t0.current) / 1000),
      })
      setResult(r)
      if (r.say_refs?.length) say?.(r.say_refs) // "Right. Say next when you're ready."
    } catch (e) {
      setError(e as Error)
    } finally {
      setBusy(false)
    }
  }

  async function skip() {
    setBusy(true)
    try {
      await post(`onboarding/${id}/check/skip`)
      onDone()
    } catch (e) {
      setError(e as Error)
      setBusy(false)
    }
  }

  if (!started) {
    return (
      <Card>
        <CardHeader>
          <CardTitle className="font-heading text-2xl">A quick check</CardTitle>
          <CardDescription className="text-pretty">
            Up to {cap} questions, two or three per subject, each picked from your last answer. If you don&apos;t
            know, say so: a guess tells your plan less. Nothing here is a grade.
          </CardDescription>
        </CardHeader>
        {error && (
          <CardContent>
            <ErrorState error={error} />
          </CardContent>
        )}
        <CardFooter className="flex flex-wrap justify-between gap-2">
          <Button variant="ghost" onClick={skip} disabled={busy}>
            Skip for now
          </Button>
          <Next busy={busy} label="Start the check" onClick={() => { setStarted(true); next() }} />
        </CardFooter>
      </Card>
    )
  }

  if (!q) return <Loading step="Choosing your first question…" rows={2} />

  if (q.done) {
    return (
      <Card>
        <CardHeader>
          <CardTitle className="font-heading text-2xl">{q.summary?.length ? "That's the check done." : "Nothing to check yet."}</CardTitle>
          <CardDescription>
            {q.summary?.length
              ? "Here's what your answers showed. Your plan uses them from the start."
              : "None of the subjects you marked has a quick check yet, so your plan starts from what you told us."}
          </CardDescription>
        </CardHeader>
        {!!q.summary?.length && (
          <CardContent>
            <ul className="flex flex-col gap-3">
              {q.summary.map((s) => (
                <SubjectLine key={s.code} s={s} />
              ))}
            </ul>
          </CardContent>
        )}
        <CardFooter className="justify-end">
          <Next busy={false} onClick={onDone} />
        </CardFooter>
      </Card>
    )
  }

  const it = q.question!
  const canAnswer = answered(it.format, value)
  return (
    <div className="flex flex-col gap-4">
      <ol className="flex flex-wrap gap-2" aria-label="Subjects in this check">
        {q.progress.subjects.map((s) => {
          const now = s.code === q.subject?.code
          return (
            <li key={s.code}>
              <Badge variant={now ? "default" : "outline"} className={cn(s.done && !now && "opacity-70")}>
                {s.done && !now ? <CheckIcon data-icon="inline-start" /> : null}
                {s.name}
              </Badge>
            </li>
          )
        })}
      </ol>
      <div className="flex flex-col gap-1.5">
        <Progress value={Math.min(100, (q.progress.asked / cap) * 100)} aria-label={`${q.progress.asked} of at most ${cap} questions`} />
        <p className="text-xs text-muted-foreground">
          Short and adaptive: once two answers on a subject agree, it moves on, so most checks end early.
        </p>
      </div>
      <Card>
        <CardHeader>
          <CardDescription className="num">
            Question {q.progress.asked + 1} of at most {cap} · {q.subject?.name}
          </CardDescription>
          <CardTitle className="text-base leading-relaxed font-normal whitespace-pre-line">
            {it.stem && <MathText text={it.stem} className="mb-2 block text-muted-foreground" />}
            <MathText text={it.text} />
          </CardTitle>
          <SourceChips sources={it.sources} className="mt-2" />
        </CardHeader>
        <CardContent className="flex flex-col gap-4">
          <AnswerControl q={it} value={value} onChange={setValue} disabled={!!result || busy} />
          {result && (
            <Alert className="animate-in fade-in-0 duration-150" role="status">
              {result.correct ? <CheckIcon /> : result.dont_know ? <CircleHelpIcon /> : <XIcon />}
              <AlertTitle>{result.correct ? "Right." : result.dont_know ? "Noted. Your plan will cover it." : "Not this time."}</AlertTitle>
              {!result.correct && result.answer && (
                <AlertDescription>
                  The answer: <MathText text={result.answer} />
                </AlertDescription>
              )}
            </Alert>
          )}
          {error && <ErrorState error={error} />}
        </CardContent>
        <CardFooter className="flex flex-wrap justify-between gap-2">
          {result ? (
            <>
              <span />
              <Next busy={busy} label="Next" onClick={next} />
            </>
          ) : (
            <>
              <Button variant="outline" onClick={() => answer(true)} disabled={busy} data-voice-role="dontknow">
                <CircleHelpIcon data-icon="inline-start" />
                Don&apos;t know
              </Button>
              <Next busy={busy} label="Check my answer" disabled={!canAnswer} onClick={() => answer(false)} />
            </>
          )}
        </CardFooter>
      </Card>
    </div>
  )
}

function SubjectLine({ s }: { s: Checked }) {
  const lv = LEVEL_WORDS[s.level] ?? LEVEL_WORDS.mixed
  return (
    <li className="flex flex-col gap-1 rounded-lg border p-3">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <span className="font-medium">{s.name}</span>
        <span className={cn("num text-sm font-medium", lv.tone)}>
          {s.right} of {s.asked} right · {lv.label}
        </span>
      </div>
      <p className="text-sm text-muted-foreground">
        <MathText text={s.words.replace(/^\d+ of \d+ right in [^.]+\.\s*/, "") || "Your plan uses these answers from the start."} />
      </p>
    </li>
  )
}

function TimeStep({ opts, initial, busy, onNext }: {
  opts: Options
  initial?: { hours_per_week?: number; session_minutes?: number; learn_by?: string[] }
  busy: boolean
  onNext: (v: { hours_per_week: number; session_minutes: number; learn_by: string[] }) => void
}) {
  const [hours, setHours] = React.useState<number>(initial?.hours_per_week ?? 6)
  const [session, setSession] = React.useState<number>(initial?.session_minutes ?? 25)
  const [learnBy, setLearnBy] = React.useState<string[]>(initial?.learn_by ?? ["short_video"])
  const ok = hours >= 1 && hours <= 40
  return (
    <Card>
      <CardHeader>
        <CardTitle className="font-heading text-2xl">How much time do you have?</CardTitle>
        <CardDescription>Outside classes. Your week is sized to this number, so pick what you can really keep up.</CardDescription>
      </CardHeader>
      <CardContent className="flex flex-col gap-6">
        <Field data-invalid={!ok || undefined}>
          <FieldLabel htmlFor="hours">Hours a week</FieldLabel>
          <div className="flex flex-wrap items-center gap-2">
            {[3, 5, 8, 12].map((h) => (
              <Button key={h} type="button" size="sm" variant={hours === h ? "secondary" : "outline"} aria-pressed={hours === h} onClick={() => setHours(h)} className="num">
                {h} h
              </Button>
            ))}
            <Input id="hours" type="number" min={1} max={40} step={1} className="num w-24" value={hours} onChange={(e) => setHours(Number(e.target.value))} aria-invalid={!ok || undefined} data-voice-role="hours" />
          </div>
          <FieldDescription>{ok ? `About ${Math.round((hours * 60) / 7)} minutes a day.` : "Between 1 and 40 hours, please."}</FieldDescription>
        </Field>
        <FieldSet>
          <FieldLegend variant="label">A usual sitting</FieldLegend>
          <ToggleGroup variant="outline" value={[String(session)]} onValueChange={(v: string[]) => v[0] && setSession(Number(v[0]))}>
            {[
              [15, "15 min, a bus ride"],
              [25, "25 min, one focused block"],
              [45, "45 min, a proper session"],
            ].map(([m, label]) => (
              <ToggleGroupItem className={PICKED} key={m} value={String(m)}>
                {label}
              </ToggleGroupItem>
            ))}
          </ToggleGroup>
        </FieldSet>
        <FieldSet>
          <FieldLegend variant="label">How do you like to learn?</FieldLegend>
          <div className="flex flex-wrap gap-2">
            {opts.learn_by.map((l) => {
              const on = learnBy.includes(l.id)
              return (
                <Button key={l.id} type="button" size="sm" variant={on ? "secondary" : "outline"} aria-pressed={on} onClick={() => setLearnBy((x) => (on ? x.filter((y) => y !== l.id) : [...x, l.id]))}>
                  {on && <CheckIcon data-icon="inline-start" />}
                  {l.name}
                </Button>
              )
            })}
          </div>
        </FieldSet>
      </CardContent>
      <CardFooter className="justify-end">
        <Next busy={busy} disabled={!ok} onClick={() => onNext({ hours_per_week: hours, session_minutes: session, learn_by: learnBy })} />
      </CardFooter>
    </Card>
  )
}

function Voice({ opts, busy, onNext }: { opts: Options; busy: boolean; onNext: (v: string) => void }) {
  const [v, setV] = React.useState("warm")
  const speech = useOnboardVoice()?.speech
  return (
    <Card>
      <CardHeader>
        <CardTitle className="font-heading text-2xl">How should the Professor talk to you?</CardTitle>
        <CardDescription>The Professor explains your plan and answers your questions. You can change this later.</CardDescription>
      </CardHeader>
      <CardContent>
        <RadioGroup value={v} onValueChange={(x) => setV(String(x))}>
          {opts.voices.map((o) => (
            <FieldLabel key={o.id} htmlFor={`v-${o.id}`}>
              <Field orientation="horizontal">
                <RadioGroupItem value={o.id} id={`v-${o.id}`} />
                <FieldContent>
                  <FieldTitle className="font-normal">{o.name}</FieldTitle>
                </FieldContent>
              </Field>
            </FieldLabel>
          ))}
        </RadioGroup>
        {speech?.available && speech.voiceUp && (
          // 2026-11-30: the tone above shapes the words; this is whether they're also read out
          <FieldLabel htmlFor="out-loud" className="mt-4">
            <Field orientation="horizontal">
              <Checkbox
                id="out-loud"
                checked={!!speech.prefs?.speech_on}
                onCheckedChange={(c) => void speech.savePrefs({ speech_on: !!c })}
              />
              <FieldContent>
                <FieldTitle className="font-normal">{COPY.guide.voice.outLoud}</FieldTitle>
                <FieldDescription>{COPY.guide.voice.outLoudHelp}</FieldDescription>
              </FieldContent>
            </Field>
          </FieldLabel>
        )}
      </CardContent>
      <CardFooter className="justify-end">
        <Next busy={busy} label="Build my plan" onClick={() => onNext(v)} />
      </CardFooter>
    </Card>
  )
}

function Finish({ id, onDone }: { id: string; onDone: () => void }) {
  const [error, setError] = React.useState<Error | null>(null)
  const ran = React.useRef(false)
  const run = React.useCallback(async () => {
    setError(null)
    try {
      await post(`onboarding/${id}/finish`)
      onDone()
    } catch (e) {
      setError(e as Error)
    }
  }, [id, onDone])
  React.useEffect(() => {
    if (ran.current) return
    ran.current = true
    run()
  }, [run])
  if (error) {
    return (
      <Alert variant="destructive">
        <TriangleAlertIcon />
        <AlertTitle>Your plan didn&apos;t build</AlertTitle>
        <AlertDescription>{error.message}</AlertDescription>
        <div className="mt-2">
          <Button size="sm" variant="outline" onClick={run}>
            Try again
          </Button>
        </div>
      </Alert>
    )
  }
  return <Loading step="Building your first plan: semesters, then this week…" rows={3} />
}

function RevealView({ r }: { r: Reveal }) {
  const router = useRouter()
  // Forget the draft in storage only: changing state here would send this page back to the first step while the
  // plan page loads. The next visit to /start starts fresh.
  const open = () => {
    try {
      window.localStorage.removeItem(KEY)
    } catch {}
    router.push(`/s/${r.student_id}`)
  }
  return (
    <div className="flex flex-col gap-6">
      <header className="flex flex-col gap-2">
        <div className="flex items-center gap-3">
          <Buddy mood="cheer" size={64} />
          <p className="flex items-center gap-2 text-sm font-medium text-muted-foreground">
            <SparklesIcon className="size-4" aria-hidden />
            Your plan is ready. I&apos;m Fundu, and I&apos;ll be with you all year.
          </p>
        </div>
        <h1 className="font-heading text-3xl font-semibold text-balance sm:text-4xl">Here&apos;s where you start, {r.name}.</h1>
        <p className="text-muted-foreground text-pretty">
          Planned for <span className="font-medium text-foreground">{r.goal}</span>
          {r.wanted_goal && <> (you picked {r.wanted_goal}; Funda can&apos;t plan that in depth yet)</>}.
          {r.other_goals.length > 0 && <> Also on your mind: {r.other_goals.join(", ")}.</>}
        </p>
      </header>

      <ReadyNextGroup sid={r.student_id} />

      <section className="flex flex-col gap-3" aria-labelledby="checked-h">
        <h2 id="checked-h" className="text-sm font-medium">
          What you showed just now
        </h2>
        {r.checked.length ? (
          <ul className="flex flex-col gap-3">
            {r.checked.map((s) => (
              <SubjectLine key={s.code} s={s} />
            ))}
          </ul>
        ) : (
          <p className="rounded-lg border border-dashed p-3 text-sm text-muted-foreground">
            {r.skipped_check
              ? "You skipped the check. Your first week starts with short checks instead."
              : "Nothing was checked yet. Your first week starts with short checks."}
          </p>
        )}
      </section>

      {(r.said.length > 0 || r.assumed_passed > 0) && (
        <section className="flex flex-col gap-3" aria-labelledby="said-h">
          <h2 id="said-h" className="text-sm font-medium">
            What you told us, not checked yet
          </h2>
          <ul className="flex flex-wrap gap-2">
            {r.said.map((s) => (
              <li key={s.code}>
                <Badge variant="outline">
                  <CircleDashedIcon data-icon="inline-start" />
                  {s.name} · {CLAIM_WORDS[s.level] ?? s.level}
                </Badge>
              </li>
            ))}
            {r.assumed_passed > 0 && (
              <li>
                <Badge variant="outline">
                  <CircleDashedIcon data-icon="inline-start" />
                  <span className="num">{r.assumed_passed}</span>&nbsp;earlier courses, counted as passed
                </Badge>
              </li>
            )}
          </ul>
          <p className="text-xs text-muted-foreground">
            Outlined means &ldquo;you said so&rdquo;. A topic counts as proven only when your answers show it.
          </p>
        </section>
      )}

      <Card>
        <CardHeader>
          <CardTitle className="font-heading text-xl">Your first plan</CardTitle>
          <CardDescription className="num">
            {r.plan.semesters} semester{r.plan.semesters === 1 ? "" : "s"} mapped
            {r.plan.week_minutes ? ` · ${Math.round(r.plan.week_minutes / 6) / 10} h of study this week` : ""}
          </CardDescription>
        </CardHeader>
        <CardContent className="flex flex-col gap-4">
          {r.plan.this_semester.length > 0 && (
            <div className="flex flex-col gap-2">
              <p className="text-xs font-medium text-muted-foreground">This semester</p>
              <ul className="flex flex-wrap gap-2">
                {r.plan.this_semester.map((c) => (
                  <li key={c.code}>
                    <Badge variant="secondary">
                      {c.name} <span className="num opacity-70">{c.code}</span>
                    </Badge>
                  </li>
                ))}
              </ul>
            </div>
          )}
          {r.plan.first_step && (
            <p className="text-sm">
              <span className="text-muted-foreground">Start with: </span>
              <span className="font-medium">{r.plan.first_step.topic}</span>
              <span className="num text-muted-foreground"> · {r.plan.first_step.minutes} min</span>
            </p>
          )}
        </CardContent>
        <CardFooter className="justify-end">
          <Button onClick={open}>
            See my plan
            <ArrowRightIcon data-icon="inline-end" />
          </Button>
        </CardFooter>
      </Card>

      <section aria-labelledby="later-h" className="flex flex-col gap-2 text-sm text-muted-foreground">
        <h2 id="later-h" className="font-medium text-foreground">
          Later, when you have two minutes
        </h2>
        <ul className="list-disc pl-5">
          {r.later.map((l) => (
            <li key={l}>{l}</li>
          ))}
        </ul>
      </section>
    </div>
  )
}


type GuideOut = {
  say_refs?: string[] // the read-back, stored for this draft (onb:…), for the voice
  mode: "readback" | "options_only" | "form_only"
  step: string
  value?: Record<string, unknown>
  readback?: string
  clarify?: string | null
}

/** Part 4 §4.4: the Professor beside the form. One line per step; on goals and time, an answer in the student's own
 *  words becomes the step's value, read back for a Yes. The form stays the only writer (the Yes saves through it). */
function Guide({ draftId, step, busy, onAccept }: {
  draftId: string | null
  step: string
  busy: boolean
  onAccept: (step: string, value: unknown) => void
}) {
  const G = COPY.guide
  const line = G.intro[step === "meet" ? "consent" : step]
  const freeText = ["goals", "sharpen", "time"].includes(step) && !!draftId
  const [text, setText] = React.useState("")
  const [out, setOut] = React.useState<GuideOut | null>(null)
  const [thinking, setThinking] = React.useState(false)
  const [ask, setAsk] = React.useState("")
  const [answer, setAnswer] = React.useState<string | null>(null)
  // 2026-11-30: the one voice of the page (components/funda/onboard-voice.tsx). It says the step's line, and free
  // words said on this step arrive here for a read-back.
  const voice = useOnboardVoice()
  const voiceKey = `guide.${step === "meet" ? "consent" : step}`
  const say = voice?.say
  const read = React.useCallback(
    async (said: string) => {
      if (!said.trim() || !draftId) return
      setText(said)
      setThinking(true)
      try {
        const o = await post<GuideOut>(`onboarding/${draftId}/guide`, { step, text: said.trim() })
        setOut(o)
        if (o.say_refs?.length) say?.(o.say_refs) // "You said: about 6 hours a week… Right? Say yes, or change it."
      } catch {
        setOut({ mode: "form_only", step })
      } finally {
        setThinking(false)
      }
    },
    [draftId, step, say]
  )
  const lastVoice = React.useRef(0)
  React.useEffect(() => {
    const g = voice?.guideText
    if (!g || g.n === lastVoice.current || !freeText) return
    lastVoice.current = g.n
    void read(g.text)
  }, [voice?.guideText, freeText, read])
  if (!line) return null
  return (
    <aside aria-label={G.title} className="flex flex-col gap-3 rounded-lg border bg-muted/30 p-4">
      <div className="flex items-start gap-2">
        <p className="flex-1 text-sm">
          <span className="font-medium">{G.title}: </span>
          {line}
        </p>
        {voice?.speech.available && voice.speech.voiceUp && (SPOKEN_KEYS as readonly string[]).includes(voiceKey) && (
          <Button
            size="icon-sm"
            variant="ghost"
            aria-label={G.readAloud}
            data-voice-skip
            onClick={() => {
              voice.speech.unlock()
              voice.speech.stopTalking()
              // a tap here plays the line even if the student chose "I'll read"
              voice.speech.speak([{ ref: `tpl:${voiceKey}`, sid: null }], true)
            }}
          >
            <Volume2Icon />
          </Button>
        )}
      </div>
      {freeText && !out && (
        <form
          className="flex gap-2"
          onSubmit={(e) => {
            e.preventDefault()
            void read(text)
          }}
        >
          <label htmlFor="guide-free" className="sr-only">{G.freeTextLabel}</label>
          <Input id="guide-free" value={text} maxLength={600} onChange={(e) => setText(e.target.value)}
                 placeholder={G.freeTextPlaceholder} />
          <Button type="submit" size="sm" disabled={thinking || !text.trim()}>
            {thinking ? G.thinking : "OK"}
          </Button>
        </form>
      )}
      {out?.mode === "readback" && out.value && (
        <div className="flex flex-col gap-2">
          <p className="text-sm">{out.readback}</p>
          {out.clarify && <p className="text-xs text-muted-foreground">{out.clarify}</p>}
          <div className="flex gap-2">
            <Button size="sm" disabled={busy} onClick={() => onAccept(step, out.value)} data-voice-role="yes">{G.yes}</Button>
            <Button size="sm" variant="ghost" onClick={() => setOut(null)} data-voice-role="change">{G.change}</Button>
          </div>
        </div>
      )}
      {out && out.mode !== "readback" && (
        <p className="text-sm text-muted-foreground">
          {out.mode === "options_only" ? out.clarify || G.pickInstead : G.formOnly}
        </p>
      )}
      {!!draftId && (
        <details className="text-sm">
          <summary className="cursor-pointer text-muted-foreground">{G.askLabel}</summary>
          {answer ? (
            <div className="mt-2 flex flex-col gap-2">
              <p>{answer}</p>
              <Button size="sm" variant="outline" className="self-start" onClick={() => { setAnswer(null); setAsk("") }}>
                {G.back}
              </Button>
            </div>
          ) : (
            <form
              className="mt-2 flex gap-2"
              onSubmit={async (e) => {
                e.preventDefault()
                if (!ask.trim()) return
                try {
                  const r = await post<{ text: string }>(`onboarding/${draftId}/ask`, { text: ask.trim(), step })
                  setAnswer(r.text)
                } catch (err) {
                  setAnswer((err as Error).message)
                }
              }}
            >
              <label htmlFor="guide-ask" className="sr-only">{G.askLabel}</label>
              <Input id="guide-ask" value={ask} maxLength={600} onChange={(e) => setAsk(e.target.value)}
                     placeholder={G.askPlaceholder} />
              <Button type="submit" size="sm" variant="outline" disabled={!ask.trim()}>Ask</Button>
            </form>
          )}
        </details>
      )}
    </aside>
  )
}
