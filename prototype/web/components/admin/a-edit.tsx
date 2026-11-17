"use client"

import * as React from "react"
import { CalendarPlusIcon, SaveIcon, TrendingDownIcon, TrendingUpIcon } from "lucide-react"
import { toast } from "sonner"

import { Button } from "@/components/ui/button"
import { Input } from "@/components/ui/input"
import { Label } from "@/components/ui/label"
import { Spinner } from "@/components/ui/spinner"
import { Textarea } from "@/components/ui/textarea"
import { ChangeCard } from "@/components/admin/a-student"
import { Section } from "@/components/admin/a-shared"
import type { EditResult, Journey, TimelineAnswer } from "@/lib/admin-a"
import { api, post, type Goal, type Student } from "@/lib/api"
import { useApi } from "@/lib/use-api"

export const sel = "h-8 rounded-lg border border-input bg-transparent px-2 text-sm"

/** The edit's answer in words: what happened, how many students re-planned. */
export function EditOutcome({ r }: { r: EditResult }) {
  return (
    <div role="status" className="flex flex-col gap-1 rounded-lg bg-muted/60 p-3 text-sm">
      <p className="font-medium">{r.message}</p>
      <p className="text-xs text-muted-foreground tabular-nums">
        {r.replanned} of {r.checked} student{r.checked === 1 ? "" : "s"} checked got a new plan. Logged as edit #{r.audit.id}.
      </p>
    </div>
  )
}

export function FieldError({ text }: { text: string | null }) {
  if (!text) return null
  return (
    <p role="alert" className="text-sm text-destructive">
      {text}
    </p>
  )
}

const errText = (e: unknown) => (e instanceof Error ? e.message : "Something went wrong.")

function skillsToText(s: Record<string, number> | undefined) {
  return Object.entries(s ?? {})
    .map(([k, v]) => `${k}: ${v}`)
    .join("\n")
}

function textToSkills(t: string): Record<string, number> | string {
  const out: Record<string, number> = {}
  for (const raw of t.split("\n")) {
    const line = raw.trim()
    if (!line) continue
    const m = line.match(/^([a-z0-9_]+)\s*[:=]\s*([0-9.]+)$/i)
    if (!m) return `This line isn't "topic: level": ${line}`
    const v = Number(m[2])
    if (!(v >= 0 && v <= 1)) return `A level is between 0 and 1: ${line}`
    out[m[1]] = v
  }
  return out
}

function ProfileForm({ sid, onChanged }: { sid: string; onChanged: () => void }) {
  const students = useApi<Student[]>("students")
  const goals = useApi<Goal[]>("goals")
  const me = students.data?.find((s) => s.id === sid)
  const [goal, setGoal] = React.useState<string | null>(null)
  const [hours, setHours] = React.useState<string | null>(null)
  const [year, setYear] = React.useState<string | null>(null)
  const [skills, setSkills] = React.useState<string | null>(null)
  const [busy, setBusy] = React.useState(false)
  const [err, setErr] = React.useState<string | null>(null)
  const [out, setOut] = React.useState<EditResult | null>(null)
  const claimed = (me as (Student & { self_declared_skills?: Record<string, number> }) | undefined)?.self_declared_skills

  async function save() {
    if (!me) return
    const body: Record<string, unknown> = {}
    if (goal !== null && goal !== me.goal_id) body.goal_id = goal
    if (hours !== null && Number(hours) !== me.weekly_hours) body.weekly_hours_available = Number(hours)
    if (year !== null && Number(year) !== me.year) body.year = Number(year)
    if (skills !== null && skills.trim()) {
      const parsed = textToSkills(skills)
      if (typeof parsed === "string") return setErr(parsed)
      body.self_declared_skills = parsed
    }
    if (!Object.keys(body).length) return setErr("Nothing changed yet.")
    setBusy(true)
    setErr(null)
    try {
      const r = await api<EditResult>(`admin/edit/student/${sid}`, { method: "PATCH", body })
      setOut(r)
      toast.success(r.message)
      setGoal(null)
      setHours(null)
      setYear(null)
      setSkills(null)
      onChanged()
    } catch (e) {
      setErr(errText(e))
    } finally {
      setBusy(false)
    }
  }

  if (!me) return <p className="text-sm text-muted-foreground">Reading the profile…</p>
  return (
    <Section title="Profile" hint="Saving re-plans this student at once. Every edit lands in the edit log.">
      <div className="grid gap-3 sm:grid-cols-3">
        <div className="flex flex-col gap-1.5 sm:col-span-3">
          <Label htmlFor="goal">Goal</Label>
          <select id="goal" className={sel} value={goal ?? me.goal_id} onChange={(e) => setGoal(e.target.value)}>
            {(goals.data ?? [{ id: me.goal_id, name: me.goal, mapped: true }]).map((g) => (
              <option key={g.id} value={g.id}>
                {g.name}
                {g.mapped ? "" : " (no topic map yet)"}
              </option>
            ))}
          </select>
        </div>
        <div className="flex flex-col gap-1.5">
          <Label htmlFor="hours">Hours a week</Label>
          <Input id="hours" inputMode="decimal" className="tabular-nums" value={hours ?? String(me.weekly_hours)} onChange={(e) => setHours(e.target.value)} />
        </div>
        <div className="flex flex-col gap-1.5">
          <Label htmlFor="year">Year</Label>
          <Input id="year" inputMode="numeric" className="tabular-nums" value={year ?? String(me.year)} onChange={(e) => setYear(e.target.value)} />
        </div>
      </div>
      <div className="flex flex-col gap-1.5">
        <Label htmlFor="skills">Replace what they said they know</Label>
        <Textarea
          id="skills"
          rows={4}
          className="font-mono text-xs"
          placeholder={"one per line, topic: level from 0 to 1\nrecursion: 0.6"}
          value={skills ?? skillsToText(claimed)}
          onChange={(e) => setSkills(e.target.value)}
        />
        <p className="text-xs text-muted-foreground">
          Leave it empty to keep their {me.claims} current claim{me.claims === 1 ? "" : "s"}; anything typed here replaces them. A claim never
          proves a topic; it only sets where practice starts.
        </p>
      </div>
      <FieldError text={err} />
      <Button className="self-start" onClick={save} disabled={busy}>
        {busy ? <Spinner data-icon="inline-start" /> : <SaveIcon data-icon="inline-start" />}
        Save and re-plan
      </Button>
      {out && <EditOutcome r={out} />}
    </Section>
  )
}

function ScoreForm({ sid, answers, onChanged }: { sid: string; answers: TimelineAnswer[]; onChanged: () => void }) {
  const [ev, setEv] = React.useState("")
  const [score, setScore] = React.useState("100")
  const [busy, setBusy] = React.useState(false)
  const [err, setErr] = React.useState<string | null>(null)
  const [out, setOut] = React.useState<EditResult | null>(null)
  const logged = answers.filter((a) => /^\d+$/.test(String(a.key))).slice(-30).reverse()
  async function save() {
    setBusy(true)
    setErr(null)
    try {
      const r = await post<EditResult>("admin/edit/score", { student_id: sid, event_id: Number(ev), score: Number(score) })
      setOut(r)
      toast.success(r.message)
      onChanged()
    } catch (e) {
      setErr(errText(e))
    } finally {
      setBusy(false)
    }
  }
  return (
    <Section title="Change one score" hint="Fixes a wrongly graded answer; the plan re-plans on the corrected evidence.">
      {logged.length === 0 ? (
        <p className="text-sm text-muted-foreground">No recorded answers to change yet.</p>
      ) : (
        <>
          <div className="grid gap-3 sm:grid-cols-[1fr_auto]">
            <div className="flex flex-col gap-1.5">
              <Label htmlFor="ev">Answer</Label>
              <select id="ev" className={sel} value={ev} onChange={(e) => setEv(e.target.value)}>
                <option value="">Pick an answer…</option>
                {logged.map((a) => (
                  <option key={a.key} value={a.key}>
                    day {Math.round(a.day)}: {a.topic.slice(0, 50)} ({a.dont_know ? "don't know" : a.correct ? "right" : "wrong"})
                  </option>
                ))}
              </select>
            </div>
            <div className="flex flex-col gap-1.5">
              <Label htmlFor="sc">New score (0 to 100)</Label>
              <Input id="sc" inputMode="numeric" className="max-w-32 tabular-nums" value={score} onChange={(e) => setScore(e.target.value)} />
            </div>
          </div>
          <FieldError text={err} />
          <Button variant="outline" className="self-start" disabled={!ev || busy} onClick={save}>
            {busy ? <Spinner data-icon="inline-start" /> : <SaveIcon data-icon="inline-start" />}
            Save and re-plan
          </Button>
          {out && <EditOutcome r={out} />}
        </>
      )}
    </Section>
  )
}

type SimOut = { change?: Parameters<typeof ChangeCard>[0]["c"] | null; line?: string; answered?: number }

function RealClock({ sid, onChanged }: { sid: string; onChanged: () => void }) {
  const [busy, setBusy] = React.useState<string | null>(null)
  const [days, setDays] = React.useState("7")
  const [last, setLast] = React.useState<SimOut | null>(null)
  const [err, setErr] = React.useState<string | null>(null)
  async function act(name: string, fn: () => Promise<SimOut | unknown>, done: string) {
    setBusy(name)
    setErr(null)
    try {
      const r = await fn()
      setLast(r && typeof r === "object" ? (r as SimOut) : null)
      toast.success(done)
      onChanged()
    } catch (e) {
      setErr(errText(e))
    } finally {
      setBusy(null)
    }
  }
  return (
    <Section
      title="Move the real student"
      hint="Unlike Fast-forward, these change this student for real: the student app shows the result. Reset to seed (System) undoes everything."
    >
      <div className="flex flex-wrap items-end gap-2">
        <div className="flex flex-col gap-1.5">
          <Label htmlFor="days">Days</Label>
          <Input id="days" inputMode="numeric" className="w-20 tabular-nums" value={days} onChange={(e) => setDays(e.target.value)} />
        </div>
        <Button
          variant="outline"
          disabled={!!busy || !(Number(days) > 0)}
          onClick={() => act("day", () => post(`students/${sid}/clock/advance`, { days: Number(days) }), `${days} days passed.`)}
        >
          {busy === "day" ? <Spinner data-icon="inline-start" /> : <CalendarPlusIcon data-icon="inline-start" />}
          Advance the clock
        </Button>
      </div>
      <div className="flex flex-wrap gap-2">
        {(
          [
            ["strong", "Simulate a strong week", TrendingUpIcon],
            ["weak", "Simulate a weak week", TrendingDownIcon],
            ["mixed", "Simulate a mixed week", CalendarPlusIcon],
          ] as const
        ).map(([q, label, Icon]) => (
          <Button key={q} variant="outline" disabled={!!busy} onClick={() => act(q, () => post<SimOut>(`sim/${sid}/week`, { quality: q }), `${label.replace("Simulate a ", "")} done.`)}>
            {busy === q ? <Spinner data-icon="inline-start" /> : <Icon data-icon="inline-start" />}
            {label}
          </Button>
        ))}
      </div>
      <FieldError text={err} />
      {last?.change && <ChangeCard c={last.change} />}
    </Section>
  )
}

export function EditTab({ sid, j, onChanged }: { sid: string; j: Journey; onChanged: () => void }) {
  const answers = j.timeline.filter((t): t is TimelineAnswer => t.kind === "answer" && t.logged)
  return (
    <div className="flex flex-col gap-4">
      <ProfileForm sid={sid} onChanged={onChanged} />
      <ScoreForm sid={sid} answers={answers} onChanged={onChanged} />
      <RealClock sid={sid} onChanged={onChanged} />
    </div>
  )
}
