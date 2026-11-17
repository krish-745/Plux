"use client"

// The motivating layer (product.md 8.2 PTS, 8.4 OUT, HOME-05, YOU-02): a readiness ring, points and a calm streak,
// outside steps with a tick, and a proof heatmap. Everything shown is computed on the server from the answer record.

import * as React from "react"
import {
  CheckIcon,
  ExternalLinkIcon,
  FlameIcon,
  SparklesIcon,
} from "lucide-react"
import { toast } from "sonner"

import { Badge } from "@/components/ui/badge"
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
  const r = (size - 14) / 2
  const c = 2 * Math.PI * r
  const v = Math.max(0, Math.min(1, value))
  const e = Math.max(0, Math.min(1 - v, extra))
  return (
    <div
      className="relative grid place-items-center"
      style={{ width: size, height: size }}
    >
      <svg
        width={size}
        height={size}
        viewBox={`0 0 ${size} ${size}`}
        aria-hidden
        className="-rotate-90"
      >
        <circle
          cx={size / 2}
          cy={size / 2}
          r={r}
          fill="none"
          strokeWidth={10}
          className="stroke-muted"
        />
        {e > 0 && (
          <circle
            cx={size / 2}
            cy={size / 2}
            r={r}
            fill="none"
            strokeWidth={10}
            strokeLinecap="round"
            strokeDasharray={`${c * e} ${c}`}
            strokeDashoffset={-c * v}
            className="stroke-[var(--proof-practising)] opacity-70 transition-all duration-700 ease-out"
          />
        )}
        <circle
          cx={size / 2}
          cy={size / 2}
          r={r}
          fill="none"
          strokeWidth={10}
          strokeLinecap="round"
          strokeDasharray={c}
          strokeDashoffset={c * (1 - v)}
          className="stroke-primary transition-[stroke-dashoffset] duration-700 ease-out"
        />
      </svg>
      <div className="absolute flex flex-col items-center text-center">
        <span className="num font-heading text-2xl font-semibold">{label}</span>
        {sub && (
          <span className="max-w-[80%] text-[11px] leading-tight text-muted-foreground">
            {sub}
          </span>
        )}
      </div>
    </div>
  )
}

/** Streak and points, small: they sit on top of readiness, never instead of it (PTS-13). */
export function StreakPoints({
  p,
  className,
}: {
  p: Points
  className?: string
}) {
  return (
    <div className={cn("flex flex-wrap items-center gap-2", className)}>
      <Badge
        variant={p.studied_today ? "default" : "secondary"}
        className="num gap-1"
      >
        <FlameIcon data-icon="inline-start" />
        {p.streak} day{p.streak === 1 ? "" : "s"}
        {p.multiplier > 1 && (
          <span className="opacity-80">· ×{p.multiplier}</span>
        )}
      </Badge>
      <Badge variant="secondary" className="num gap-1">
        <SparklesIcon data-icon="inline-start" />
        {p.points.toLocaleString()} points
      </Badge>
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
              "rounded-lg border p-3 transition-colors",
              done && "bg-muted/50"
            )}
          >
            <div className="flex items-start gap-3">
              <Button
                size="icon-sm"
                variant={done ? "default" : "outline"}
                className="mt-0.5 shrink-0 rounded-full"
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
              </div>
            </div>
          </li>
        )
      })}
    </ol>
  )
}

/** Four weeks of passed checks, one square a day (YOU-02). */
export function Heatmap({ p }: { p: Points }) {
  const max = Math.max(1, ...p.heatmap.map((d) => d.checks))
  return (
    <div className="flex flex-col gap-2">
      <div
        className="grid grid-cols-7 gap-1.5"
        role="img"
        aria-label={`Passed checks a day over the last ${p.heatmap.length} days`}
      >
        {p.heatmap.map((d) => (
          <div
            key={d.day}
            title={`${dayLabel(d.day)}: ${d.checks} passed check${d.checks === 1 ? "" : "s"}`}
            className="aspect-square rounded-[4px] bg-muted"
            style={
              d.checks
                ? {
                    background: `color-mix(in oklab, var(--primary) ${25 + (75 * d.checks) / max}%, transparent)`,
                  }
                : undefined
            }
          />
        ))}
      </div>
      <p className="num text-xs text-muted-foreground">
        This week: {p.this_week.checks} passed check
        {p.this_week.checks === 1 ? "" : "s"} across {p.this_week.topics} topic
        {p.this_week.topics === 1 ? "" : "s"}. Longest run: {p.longest} day
        {p.longest === 1 ? "" : "s"}.
      </p>
    </div>
  )
}

/** The finish screen's moment (PTS-01: points make proof feel good). */
export function Earned({ p }: { p: Points }) {
  if (!p.earned) return null
  return (
    <div
      role="status"
      className="flex flex-wrap items-center gap-3 rounded-xl border border-primary/30 bg-primary/10 p-4 motion-safe:animate-in motion-safe:zoom-in-95 motion-safe:fade-in"
    >
      <SparklesIcon className="size-6 text-primary" aria-hidden />
      <div className="flex flex-col">
        <span className="num font-heading text-xl font-semibold">
          +{p.earned} points
        </span>
        <span className="num text-xs text-muted-foreground">
          {p.points.toLocaleString()} in all · {p.streak}-day run
          {p.multiplier > 1 ? ` (×${p.multiplier})` : ""}
        </span>
      </div>
    </div>
  )
}
