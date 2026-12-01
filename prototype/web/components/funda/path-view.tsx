"use client"

// PLAN-01/PLAN-04 at the "this week" distance: the week as a path you walk, not a table. Checked topics first,
// then outside steps (OUT-01..03). Done stops are ticked, the next one is marked "you are here".

import * as React from "react"
import Link from "next/link"
import { CheckIcon, ExternalLinkIcon, FlagIcon,
  TimerIcon, MapPinIcon } from "lucide-react"

import { Badge } from "@/components/ui/badge"
import { Button } from "@/components/ui/button"
import { ErrorState, Loading } from "@/components/funda/states"
import { OutsideSteps } from "@/components/funda/progress-bits"
import { cn } from "@/lib/utils"
import type { WeekPlan } from "@/lib/api"
import { useApi } from "@/lib/use-api"

export function PathView({ sid }: { sid: string }) {
  const { data, error, reload } = useApi<WeekPlan>(`students/${sid}/plan/week`)
  const [all, setAll] = React.useState(false)
  if (error) return <ErrorState error={error} onRetry={reload} />
  if (!data) return <Loading step="Laying out your path…" />
  const blocks = data.blocks.filter((b) => b.assessed)
  const next = blocks.findIndex((b) => !b.done)
  const done = blocks.filter((b) => b.done).length
  const outside = data.outside ?? []
  return (
    <div className="flex flex-col gap-6">
      <p className="num text-sm text-muted-foreground">
        {done} of {blocks.length} checked topics done this week
        {outside.length
          ? `, plus ${outside.length} outside step${outside.length === 1 ? "" : "s"}`
          : ""}
        .
      </p>
      <ol className="relative flex flex-col gap-3 pl-12">
        <span
          aria-hidden
          className="absolute top-4 bottom-4 left-[19px] w-0.5 rounded-full bg-border"
        />
        {blocks
          .slice(0, all ? undefined : Math.max(12, next + 6))
          .map((b, i) => {
            const here = i === next
            return (
              <li key={b.topic} className="relative">
                <span
                  aria-hidden
                  className={cn(
                    "absolute top-2 -left-12 grid size-10 place-items-center rounded-full border-2 bg-background text-sm font-semibold",
                    b.done &&
                      "border-primary bg-primary text-primary-foreground",
                    here &&
                      "border-primary ring-4 ring-primary/20 motion-safe:animate-pulse"
                  )}
                >
                  {b.done ? (
                    <CheckIcon className="size-5" />
                  ) : here ? (
                    <MapPinIcon className="size-5 text-primary" />
                  ) : (
                    i + 1
                  )}
                </span>
                <div
                  className={cn(
                    "flex flex-wrap items-center justify-between gap-3 rounded-xl border p-3",
                    here && "border-primary/40 bg-primary/5",
                    b.done && "opacity-75"
                  )}
                >
                  <div className="flex min-w-0 flex-col">
                    <span className="font-medium [overflow-wrap:anywhere]">
                      {b.topic_name}
                    </span>
                    <span className="text-xs text-muted-foreground">
                      {b.done
                        ? "Done this week"
                        : here
                          ? "You are here"
                          : b.reason_words}
                      <span className="num"> · {b.minutes} min</span>
                    </span>
                  </div>
                  {!b.done && (
                    <Button
                      size="sm"
                      variant={here ? "default" : "outline"}
                      render={<Link href={`/s/${sid}/practise/${b.topic}`} />}
                      nativeButton={false}
                    >
                      {here ? "Start" : "Open"}
                    </Button>
                  )}
                </div>
              </li>
            )
          })}
        {!all && blocks.length > Math.max(12, next + 6) && (
          <li>
            <Button
              variant="link"
              className="px-0"
              onClick={() => setAll(true)}
            >
              Show {blocks.length - Math.max(12, next + 6)} more stops this week
            </Button>
          </li>
        )}
        <li className="relative">
          <span
            aria-hidden
            className="absolute top-1 -left-12 grid size-10 place-items-center rounded-full bg-[var(--proof-practising)] text-[#1B1400]"
          >
            <TimerIcon className="size-4" />
          </span>
          <div className="flex flex-wrap items-center gap-3 pt-2">
            <div>
              <p className="font-semibold">Mock test</p>
              <p className="text-sm text-muted-foreground">20 minutes, one question per practised topic. Counts extra as proof.</p>
            </div>
            <Button size="sm" variant="secondary" nativeButton={false} render={<Link href={`/s/${sid}/mock`} />}>
              Take it
            </Button>
          </div>
        </li>
        <li className="relative">
          <span
            aria-hidden
            className="absolute top-1 -left-12 grid size-10 place-items-center rounded-full border-2 border-dashed bg-background"
          >
            <FlagIcon className="size-4 text-muted-foreground" />
          </span>
          <p className="pt-3 text-sm text-muted-foreground">
            End of the week. The plan for next week builds on what you proved.
          </p>
        </li>
      </ol>
      {outside.length > 0 && (
        <section className="flex flex-col gap-3" aria-labelledby="outside-h">
          <div className="flex items-center gap-2">
            <h2 id="outside-h" className="text-lg font-semibold">
              Outside steps
            </h2>
            <Badge variant="secondary">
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
