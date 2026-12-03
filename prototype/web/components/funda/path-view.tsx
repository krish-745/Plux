"use client"

// PLAN-01/PLAN-04 at the "this week" distance: the week as a path you walk. Checked topics first,
// then outside steps (OUT-01..03). A dense list: status glyph, topic, reason, minutes, one small action.

import * as React from "react"
import Link from "next/link"
import { ExternalLinkIcon, FlagIcon, TimerIcon } from "lucide-react"

import { Badge } from "@/components/ui/badge"
import { Button } from "@/components/ui/button"
import { ErrorState, Loading } from "@/components/funda/states"
import { OutsideSteps } from "@/components/funda/progress-bits"
import { cn } from "@/lib/utils"
import type { WeekPlan } from "@/lib/api"
import { useApi } from "@/lib/use-api"

export type GlyphState = "not_started" | "current" | "practising" | "proven" | "review" | "skipped" | "claimed"

const GLYPH_COLOUR: Record<GlyphState, string> = {
  not_started: "text-muted-foreground",
  current: "text-primary",
  practising: "text-amber-600 dark:text-amber-400",
  proven: "text-[var(--proof-proven)]",
  review: "text-sky-600 dark:text-sky-400",
  skipped: "text-muted-foreground",
  claimed: "text-muted-foreground",
}

/**
 * Linear-style status glyph, 14px. Shape carries the state (empty, half, full check, dashed);
 * colour only repeats it. Always sits next to a word or an aria-label.
 */
export function StatusGlyph({
  state,
  className,
  label,
  tone,
}: {
  state: GlyphState
  className?: string
  label?: string
  /** Replaces the state colour, e.g. a half circle in green for "part done". */
  tone?: string
}) {
  const common = {
    viewBox: "0 0 16 16",
    className: cn("size-3.5 shrink-0", tone ?? GLYPH_COLOUR[state], className),
    fill: "none",
    stroke: "currentColor",
    strokeWidth: 1.5,
    role: label ? "img" : undefined,
    "aria-label": label,
    "aria-hidden": label ? undefined : true,
  } as const
  switch (state) {
    case "proven":
      return (
        <svg {...common}>
          <circle cx="8" cy="8" r="7" fill="currentColor" stroke="none" />
          <path d="M5 8.2l2 2 4-4.2" stroke="var(--background)" strokeWidth={1.75} strokeLinecap="round" strokeLinejoin="round" />
        </svg>
      )
    case "practising":
      return (
        <svg {...common}>
          <circle cx="8" cy="8" r="6.25" />
          <path d="M8 3.5a4.5 4.5 0 0 1 0 9z" fill="currentColor" stroke="none" />
        </svg>
      )
    case "review":
      return (
        <svg {...common}>
          <circle cx="8" cy="8" r="6.25" />
          <path d="M8 3.5a4.5 4.5 0 0 1 4.5 4.5H8z" fill="currentColor" stroke="none" />
        </svg>
      )
    case "current":
      return (
        <svg {...common}>
          <circle cx="8" cy="8" r="6.25" />
          <circle cx="8" cy="8" r="2.5" fill="currentColor" stroke="none" />
        </svg>
      )
    case "skipped":
    case "claimed":
      return (
        <svg {...common}>
          <circle cx="8" cy="8" r="6.25" strokeDasharray="2.4 2.2" />
        </svg>
      )
    default:
      return (
        <svg {...common}>
          <circle cx="8" cy="8" r="6.25" />
        </svg>
      )
  }
}

export function PathView({ sid }: { sid: string }) {
  const { data, error, reload } = useApi<WeekPlan>(`students/${sid}/plan/week`)
  const [all, setAll] = React.useState(false)
  if (error) return <ErrorState error={error} onRetry={reload} />
  if (!data) return <Loading step="Laying out your path…" />
  const blocks = data.blocks.filter((b) => b.assessed)
  const next = blocks.findIndex((b) => !b.done)
  const done = blocks.filter((b) => b.done).length
  const outside = data.outside ?? []
  const cut = Math.max(12, next + 6)
  return (
    <div className="flex flex-col gap-5">
      <p className="text-sm text-muted-foreground">
        <span className="num font-mono text-foreground">
          {done}/{blocks.length}
        </span>{" "}
        checked topics done this week
        {outside.length ? (
          <>
            , plus <span className="num font-mono text-foreground">{outside.length}</span> outside step
            {outside.length === 1 ? "" : "s"}
          </>
        ) : null}
        .
      </p>
      <ol className="relative overflow-hidden rounded-md border bg-card">
        <span aria-hidden className="absolute top-0 bottom-0 left-[19px] w-px bg-border" />
        {blocks.slice(0, all ? undefined : cut).map((b, i) => {
          const here = i === next
          const state: GlyphState = b.done ? "proven" : here ? "current" : "not_started"
          return (
            <li
              key={b.topic}
              aria-current={here ? "step" : undefined}
              className={cn(
                "relative flex min-h-10 items-center gap-3 border-b py-1.5 pr-2 pl-3 text-sm last:border-b-0",
                here && "bg-primary/[0.06]"
              )}
            >
              {here && <span aria-hidden className="absolute inset-y-0 left-0 w-0.5 bg-primary" />}
              <span className="relative z-10 grid size-4 place-items-center bg-card">
                <StatusGlyph state={state} label={b.done ? "done" : here ? "you are here" : "not started"} />
              </span>
              <span className="flex min-w-0 flex-1 items-baseline gap-2">
                <span className={cn("min-w-0 truncate font-medium", b.done && "text-muted-foreground")}>{b.topic_name}</span>
                <span className="hidden min-w-0 truncate text-xs text-muted-foreground sm:inline">
                  {b.done ? "Done this week" : here ? "You are here" : b.reason_words}
                </span>
              </span>
              <span className="num shrink-0 font-mono text-xs text-muted-foreground">{b.minutes}m</span>
              {b.done ? (
                <span className="w-14 shrink-0 text-right text-xs text-[var(--proof-proven)]">Done</span>
              ) : (
                <Button
                  size="xs"
                  variant={here ? "default" : "ghost"}
                  className="w-14 shrink-0"
                  render={<Link href={`/s/${sid}/practise/${b.topic}`} />}
                  nativeButton={false}
                >
                  {here ? "Start" : "Open"}
                </Button>
              )}
            </li>
          )
        })}
        {!all && blocks.length > cut && (
          <li className="relative border-b py-1 pl-9">
            <Button variant="link" size="sm" className="px-0" onClick={() => setAll(true)}>
              Show <span className="num font-mono">{blocks.length - cut}</span> more this week
            </Button>
          </li>
        )}
        <li className="relative flex min-h-10 items-center gap-3 border-b py-1.5 pr-2 pl-3 text-sm">
          <span className="relative z-10 grid size-4 place-items-center bg-card">
            <TimerIcon className="size-3.5 text-amber-600 dark:text-amber-400" strokeWidth={1.5} aria-hidden />
          </span>
          <span className="flex min-w-0 flex-1 flex-col sm:flex-row sm:items-baseline sm:gap-2">
            <span className="font-medium">Mock test</span>
            <span className="text-xs text-muted-foreground">
              One question per practised topic. Counts extra as proof.
            </span>
          </span>
          <span className="num shrink-0 font-mono text-xs text-muted-foreground">20m</span>
          <Button
            size="xs"
            variant="outline"
            className="w-14 shrink-0"
            nativeButton={false}
            render={<Link href={`/s/${sid}/mock`} />}
          >
            Take it
          </Button>
        </li>
        <li className="relative flex min-h-10 items-center gap-3 py-1.5 pr-2 pl-3 text-sm text-muted-foreground">
          <span className="relative z-10 grid size-4 place-items-center bg-card">
            <FlagIcon className="size-3.5" strokeWidth={1.5} aria-hidden />
          </span>
          <span className="text-xs">End of the week. Next week&apos;s plan builds on what you proved.</span>
        </li>
      </ol>
      {outside.length > 0 && (
        <section className="flex flex-col gap-2" aria-labelledby="outside-h">
          <div className="flex items-center gap-2">
            <h2 id="outside-h" className="text-sm font-semibold">
              Outside steps
            </h2>
            <Badge variant="outline" className="rounded-sm">
              <ExternalLinkIcon data-icon="inline-start" />
              opens outside Funda
            </Badge>
          </div>
          <OutsideSteps sid={sid} steps={outside} onChange={reload} />
        </section>
      )}
    </div>
  )
}
