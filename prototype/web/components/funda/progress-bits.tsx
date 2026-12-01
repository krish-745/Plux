"use client"

// The motivating layer (product.md 8.2 PTS, 8.4 OUT, HOME-05, YOU-02): a readiness ring, points and a calm streak,
// outside steps with a tick, and a proof heatmap. Everything shown is computed on the server from the answer record.

import * as React from "react"
import { CalendarDaysIcon, CheckIcon, ExternalLinkIcon } from "lucide-react"
import { toast } from "sonner"

import { AnswerControl, answered, type AnswerValue } from "@/components/funda/answer-control"
import { MathText } from "@/components/funda/math-text"
import { Button } from "@/components/ui/button"
import { cn } from "@/lib/utils"
import { dayLabel, post, type OutsideStep, type Points } from "@/lib/api"

export function Ring({
  value,
  label,
  sub,
  size = 132,
  extra = 0,
}: {
  value: number
  label: string
  sub?: string
  size?: number
  /** a second, lighter arc after the first: work in progress (practising), so effort shows before proof does */
  extra?: number
}) {
  const stroke = 5
  const r = (size - stroke - 2) / 2
  const c = 2 * Math.PI * r
  const v = Math.max(0, Math.min(1, value))
  const e = Math.max(0, Math.min(1 - v, extra))
  return (
    <div className="relative grid place-items-center" style={{ width: size, height: size }}>
      <svg width={size} height={size} viewBox={`0 0 ${size} ${size}`} aria-hidden className="-rotate-90">
        <circle cx={size / 2} cy={size / 2} r={r} fill="none" strokeWidth={stroke} className="stroke-muted" />
        {e > 0 && (
          <circle
            cx={size / 2}
            cy={size / 2}
            r={r}
            fill="none"
            strokeWidth={stroke}
            strokeDasharray={`${c * e} ${c}`}
            strokeDashoffset={-c * v}
            className="stroke-[var(--proof-practising)] opacity-60 transition-all duration-200 ease-out"
          />
        )}
        <circle
          cx={size / 2}
          cy={size / 2}
          r={r}
          fill="none"
          strokeWidth={stroke}
          strokeDasharray={c}
          strokeDashoffset={c * (1 - v)}
          className="stroke-[var(--proof-proven)] transition-[stroke-dashoffset] duration-200 ease-out"
        />
      </svg>
      <div className="absolute flex flex-col items-center text-center">
        <span className="font-mono text-2xl font-semibold tracking-tight">{label}</span>
        {sub && <span className="max-w-[80%] text-[11px] leading-tight text-muted-foreground">{sub}</span>}
      </div>
    </div>
  )
}

/** Streak and points, small and as data: they sit on top of readiness, never instead of it (PTS-13). */
export function StreakPoints({ p, className }: { p: Points; className?: string }) {
  return (
    <div className={cn("flex flex-wrap items-center gap-x-3 gap-y-1 text-xs text-muted-foreground", className)}>
      <span className="inline-flex items-center gap-1.5" title={p.studied_today ? "Today counts" : undefined}>
        <CalendarDaysIcon className="size-3.5" strokeWidth={1.5} aria-hidden />
        <span className={cn("font-mono", p.studied_today && "text-foreground")}>{p.streak}</span>
        active day{p.streak === 1 ? "" : "s"}
        {p.multiplier > 1 && <span className="font-mono text-foreground">×{p.multiplier}</span>}
      </span>
      <span aria-hidden>·</span>
      <span>
        <span className="font-mono text-foreground">{p.points.toLocaleString()}</span> pts
      </span>
    </div>
  )
}

/** One calm line about the run (PTS-12: a broken streak is stated once, without drama). */
export function StreakLine({ p }: { p: Points }) {
  if (p.studied_today)
    return <>Today counts. One passed check is enough for a day.</>
  if (p.broken)
    return (
      <>
        New run starts with your next passed check. Your longest so far:{" "}
        {p.longest} days.
      </>
    )
  if (p.streak > 0)
    return (
      <>
        One passed check today keeps your {p.streak}-day run going. Five minutes
        is enough.
      </>
    )
  return <>Pass one check to start a run. Five minutes is enough.</>
}

const ROLE: Record<string, string> = {
  teach: "Read",
  video: "Watch",
  practice: "Practise",
  discussion: "Discuss",
  platform: "Try",
}

type IssuedCheck = {
  status: "question"
  attempt_id: string
  question: { format: "mcq" | "msq" | "numeric"; text: string; stem: string | null; options: string[] | null }
}
type OutsideCheckResponse = IssuedCheck | { status: "unavailable" | "checked" }
type OutsideCheckResult = { checked: boolean }

function OutsideCheck({ sid, step, onChange }: { sid: string; step: OutsideStep; onChange?: () => void }) {
  const [issued, setIssued] = React.useState<IssuedCheck>()
  const [value, setValue] = React.useState<AnswerValue>()
  const [busy, setBusy] = React.useState(false)
  const [checked, setChecked] = React.useState(false)
  const [message, setMessage] = React.useState("")
  const route = `students/${sid}/outside/${step.skill}/check`

  async function start() {
    setBusy(true)
    setMessage("")
    try {
      const result = await post<OutsideCheckResponse>(route)
      if (result.status === "question") {
        setValue(undefined)
        setIssued(result)
      } else if (result.status === "checked") {
        setChecked(true)
        onChange?.()
      } else {
        setMessage("No unused check is available for this step.")
        onChange?.()
      }
    } catch {
      setMessage("The check couldn't open. Try again.")
    } finally {
      setBusy(false)
    }
  }

  async function submit(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault()
    if (!issued || !answered(issued.question.format, value) || busy) return
    setBusy(true)
    setMessage("")
    try {
      const result = await post<OutsideCheckResult>(`${route}/answer`, { attempt_id: issued.attempt_id, response: value })
      setIssued(undefined)
      setChecked(result.checked)
      if (!result.checked) setMessage("That answer didn't pass. You can try another question.")
      onChange?.()
    } catch {
      setIssued(undefined)
      setMessage("The answer couldn't be submitted. Reopen the check to try again.")
    } finally {
      setBusy(false)
    }
  }

  if (step.checked || checked) return <p className="text-sm font-medium" role="status">Check passed</p>
  return (
    <div className="mt-2 space-y-2">
      {issued ? (
        <form className="space-y-3" onSubmit={submit}>
          {issued.question.stem && <MathText text={issued.question.stem} />}
          <p className="text-sm"><MathText text={issued.question.text} /></p>
          <AnswerControl
            q={{ ...issued.question, item_id: issued.attempt_id }}
            value={value}
            onChange={setValue}
            disabled={busy}
          />
          <Button size="sm" type="submit" disabled={busy || !answered(issued.question.format, value)}>
            Submit answer
          </Button>
        </form>
      ) : (
        <Button size="sm" type="button" variant="outline" disabled={busy} onClick={start}>
          {busy ? "Opening check…" : "Start check"}
        </Button>
      )}
      {message && <p className="text-sm text-muted-foreground" role="status">{message}</p>}
    </div>
  )
}

export function OutsideSteps({
  sid,
  steps,
  onChange,
  limit,
}: {
  sid: string
  steps: OutsideStep[]
  onChange?: () => void
  limit?: number
}) {
  const [local, setLocal] = React.useState<Record<string, boolean>>({})
  if (!steps.length) return null
  async function tick(s: OutsideStep, done: boolean) {
    setLocal((m) => ({ ...m, [s.skill]: done }))
    try {
      await post(`students/${sid}/outside/${s.skill}`, { done })
      if (done)
        toast.success(
          "Marked as done. It counts as “you said so” until a check backs it up."
        )
      onChange?.()
    } catch {
      setLocal((m) => ({ ...m, [s.skill]: !done }))
      toast.error("That didn't save. Try again.")
    }
  }
  return (
    <ol className="flex flex-col gap-2">
      {steps.slice(0, limit).map((s) => {
        const done = local[s.skill] ?? s.done
        return (
          <li
            key={s.skill}
            className={cn(
              "rounded-md border px-3 py-2.5 transition-colors duration-150",
              done && "bg-muted/50"
            )}
          >
            <div className="flex items-start gap-3">
              <Button
                size="icon-sm"
                variant={done ? "default" : "outline"}
                className="mt-0.5 shrink-0 rounded-[4px]"
                aria-pressed={done}
                aria-label={
                  done ? `Undo: ${s.name} done` : `Mark ${s.name} as done`
                }
                onClick={() => tick(s, !done)}
              >
                <CheckIcon />
              </Button>
              <div className="flex min-w-0 flex-1 flex-col gap-1">
                <p
                  className={cn(
                    "font-medium [overflow-wrap:anywhere]",
                    done && "text-muted-foreground line-through"
                  )}
                >
                  {s.name}
                </p>
                <p className="text-xs text-muted-foreground">
                  {s.area} · by {dayLabel(s.due_day)}
                </p>
                <ul className="flex flex-col gap-0.5">
                  {s.resources.slice(0, 3).map((r) => (
                    <li key={r.id + r.url}>
                      <a
                        href={r.url}
                        target="_blank"
                        rel="noreferrer noopener"
                        className="inline-flex max-w-full items-center gap-1.5 text-sm underline-offset-4 hover:underline"
                      >
                        <span className="shrink-0 text-xs text-muted-foreground">
                          {ROLE[r.role] ?? "Open"}
                        </span>
                        <span className="line-clamp-1">{r.title}</span>
                        <ExternalLinkIcon
                          className="size-3 shrink-0 text-muted-foreground"
                          aria-label="opens in a new tab"
                        />
                      </a>
                    </li>
                  ))}
                </ul>
                {s.check_available && <OutsideCheck key={sid} sid={sid} step={s} onChange={onChange} />}
              </div>
            </div>
          </li>
        )
      })}
    </ol>
  )
}

/**
 * Passed checks a day, laid out like a contribution graph (YOU-02): one column per week of the simulated
 * calendar (oldest on the left), one row per day of that week.
 */
export function Heatmap({ p }: { p: Points }) {
  const max = Math.max(1, ...p.heatmap.map((d) => d.checks))
  const level = (n: number) => (n ? Math.min(4, Math.ceil((4 * n) / max)) : 0)
  const fill = (l: number) => (l ? `var(--heat-${l})` : undefined)
  const byDay = new Map(p.heatmap.map((d) => [Math.floor(d.day), d.checks]))
  const weekOf = (day: number) => Math.floor(day / 7)
  const first = p.heatmap.length ? weekOf(Math.min(...p.heatmap.map((d) => d.day))) : 0
  const last = p.heatmap.length ? weekOf(Math.max(...p.heatmap.map((d) => d.day))) : 0
  const weeks = Array.from({ length: last - first + 1 }, (_, i) => first + i)
  const plural = (n: number, word: string) => `${word}${n === 1 ? "" : "s"}`
  const cell = "aspect-square w-full rounded-[2px] bg-muted outline outline-1 -outline-offset-1 outline-foreground/5"
  return (
    <div className="flex flex-col gap-2">
      <div className="overflow-x-auto">
        <div
          role="img"
          aria-label={`Passed checks a day over ${weeks.length} ${plural(weeks.length, "week")}`}
          className="grid gap-[3px] font-mono text-[10px] leading-none text-muted-foreground"
          style={{
            gridTemplateColumns: `auto repeat(${weeks.length}, minmax(12px, 1fr))`,
            maxWidth: `calc(1.5rem + ${weeks.length} * 31px)`,
          }}
        >
          <span aria-hidden />
          {weeks.map((w) => (
            <span key={`w${w}`} aria-hidden className="pb-0.5 text-center">
              W{w + 1}
            </span>
          ))}
          {Array.from({ length: 7 }, (_, d) => (
            <React.Fragment key={`d${d}`}>
              <span aria-hidden className="flex items-center pr-1">
                {d % 3 === 0 ? `D${d + 1}` : ""}
              </span>
              {weeks.map((w) => {
                const day = w * 7 + d
                const checks = byDay.get(day)
                return checks === undefined ? (
                  <span key={day} aria-hidden className="aspect-square w-full" />
                ) : (
                  <span
                    key={day}
                    title={`${dayLabel(day)}: ${checks} passed ${plural(checks, "check")}`}
                    className={cell}
                    style={{ background: fill(level(checks)) }}
                  />
                )
              })}
            </React.Fragment>
          ))}
        </div>
      </div>
      <div className="flex items-center gap-[3px] text-[11px] text-muted-foreground" aria-hidden>
        <span className="mr-1">Less</span>
        {[0, 1, 2, 3, 4].map((l) => (
          <span
            key={l}
            className="size-3 rounded-[2px] bg-muted outline outline-1 -outline-offset-1 outline-foreground/5"
            style={{ background: fill(l) }}
          />
        ))}
        <span className="ml-1">More</span>
      </div>
      <p className="text-xs text-muted-foreground">
        This week so far: <span className="num font-mono text-foreground">{p.this_week.checks}</span>{" "}
        {plural(p.this_week.checks, "check")} passed
        {p.this_week.checks > 0 && (
          <>
            {" "}
            across <span className="num font-mono text-foreground">{p.this_week.topics}</span>{" "}
            {plural(p.this_week.topics, "topic")}
          </>
        )}
        .{" "}
        {p.streak > 0 && (
          <>
            {p.studied_today ? "Current run" : "Last active run"}:{" "}
            <span className="num font-mono text-foreground">{p.streak}</span> {plural(p.streak, "day")}.{" "}
          </>
        )}
        Longest: <span className="num font-mono text-foreground">{p.longest}</span>.
      </p>
    </div>
  )
}

/** The finish screen's points line (PTS-01): what was earned, as data. */
export function Earned({ p }: { p: Points }) {
  if (!p.earned) return null
  return (
    <div
      role="status"
      className="flex flex-wrap items-baseline gap-x-3 gap-y-1 rounded-md border bg-card px-3 py-2 motion-safe:animate-[fade-up_180ms_var(--ease-out)]"
    >
      <span className="font-mono text-base font-semibold">+{p.earned} pts</span>
      <span className="font-mono text-xs text-muted-foreground">
        {p.points.toLocaleString()} total · {p.streak} active day{p.streak === 1 ? "" : "s"}
        {p.multiplier > 1 ? ` · ×${p.multiplier}` : ""}
      </span>
    </div>
  )
}
