"use client"

import Link from "next/link"
import { ChevronRightIcon, RotateCcwIcon } from "lucide-react"

import { StatusGlyph } from "@/components/funda/path-view"
import { cn } from "@/lib/utils"
import type { PastBlock, PastBlockStatus, PastItemStatus, PastWeek, PastWeeks as PastWeeksT } from "@/lib/api"
import { useApi } from "@/lib/use-api"

// Status words a student sees. Never "failed" or "missed": a wrong answer needs another go, an untouched task was skipped.
const BLOCK_WORD: Record<PastBlockStatus, string> = {
  done: "Done",
  partial: "Part done",
  failed: "Needs another go",
  missed: "Skipped",
}
const ITEM_WORD: Record<PastItemStatus, string> = { done: "Done", failed: "Needs another go", missed: "Skipped" }

const TONE: Record<PastBlockStatus, string> = {
  done: "text-[var(--proof-proven)]",
  partial: "text-[var(--proof-proven)]",
  failed: "text-orange-600 dark:text-orange-400",
  missed: "text-muted-foreground",
}

// Linear-style glyphs: full check = done, half = part done, dashed = skipped, a retry arrow = needs another go.
function BlockMark({ status }: { status: PastBlockStatus }) {
  if (status === "done") return <StatusGlyph state="proven" />
  if (status === "partial") return <StatusGlyph state="practising" tone={TONE.partial} />
  if (status === "missed") return <StatusGlyph state="skipped" />
  return <RotateCcwIcon className={cn("size-3.5 shrink-0", TONE.failed)} strokeWidth={1.5} aria-hidden />
}

function ItemMark({ status }: { status: PastItemStatus }) {
  if (status === "done") return <StatusGlyph state="proven" className="size-3" />
  if (status === "failed")
    return <RotateCcwIcon className={cn("size-3 shrink-0", TONE.failed)} strokeWidth={1.5} aria-hidden />
  return <StatusGlyph state="skipped" className="size-3" />
}

const activityName = (a: string) => {
  const s = a.replaceAll("_", " ")
  return s.charAt(0).toUpperCase() + s.slice(1)
}

/** One bar split by task outcome: done, needs another go, skipped. The words beside it carry the meaning. */
function TallyBar({ done, retry, skipped }: { done: number; retry: number; skipped: number }) {
  const total = done + retry + skipped
  if (!total) return null
  const seg = (n: number, bg: string) => (n ? <span className={bg} style={{ width: `${(n / total) * 100}%` }} /> : null)
  return (
    <span aria-hidden className="flex h-1 w-full overflow-hidden rounded-full bg-muted">
      {seg(done, "bg-[var(--proof-proven)]")}
      {seg(retry, "bg-orange-500")}
      {seg(skipped, "bg-muted-foreground/40")}
    </span>
  )
}

function tallyLine(w: PastWeek) {
  const { done = 0, failed = 0, missed = 0 } = w.summary.items
  const total = done + failed + missed
  const parts = [`${done} of ${total} tasks done`]
  if (failed) parts.push(`${failed} to retry`)
  if (missed) parts.push(`${missed} skipped`)
  return parts.join(" · ")
}

function BlockRow({ b, sid }: { b: PastBlock; sid: string }) {
  const assessed = b.items.some((i) => i.assessed)
  return (
    <li>
      <details className="group/b">
        <summary className="flex min-h-9 cursor-pointer list-none items-center gap-2.5 px-3 py-1.5 text-sm hover:bg-muted/50 outline-none select-none focus-visible:ring-3 focus-visible:ring-ring/50 [&::-webkit-details-marker]:hidden">
          <BlockMark status={b.status} />
          <span className="min-w-0 flex-1 truncate font-medium">{b.name}</span>
          <span className={cn("shrink-0 text-xs", b.status === "partial" ? "text-muted-foreground" : TONE[b.status])}>
            {BLOCK_WORD[b.status]}
          </span>
          <ChevronRightIcon
            className="size-4 shrink-0 text-muted-foreground transition-transform duration-150 ease-out group-open/b:rotate-90 motion-reduce:transition-none"
            aria-hidden
          />
        </summary>
        <div className="flex flex-col gap-2 border-t bg-muted/30 py-2 pr-3 pl-9">
          <ul className="flex flex-col gap-1">
            {b.items.map((i) => (
              <li key={i.id} className="flex items-center gap-2 text-sm">
                <ItemMark status={i.status} />
                <span className="min-w-0 flex-1 truncate">{activityName(i.activity)}</span>
                <span className="sr-only">{ITEM_WORD[i.status]}</span>
                <span className="num shrink-0 font-mono text-xs text-muted-foreground">{i.minutes} min</span>
              </li>
            ))}
          </ul>
          {(b.status === "failed" || b.status === "partial") && assessed && (
            <Link
              href={`/s/${sid}/practise/${b.topic}`}
              className="self-start text-sm font-medium text-primary underline-offset-4 hover:underline"
            >
              Give it another go
            </Link>
          )}
        </div>
      </details>
    </li>
  )
}

function WeekCard({ w, sid, open }: { w: PastWeek; sid: string; open: boolean }) {
  const { done = 0, failed = 0, missed = 0 } = w.summary.items
  const changed = w.version_to > w.version_from
  return (
    <details open={open} className="group/w overflow-hidden rounded-md border bg-card">
      <summary className="flex cursor-pointer list-none flex-col gap-1.5 px-3 py-2.5 outline-none select-none focus-visible:ring-3 focus-visible:ring-ring/50 [&::-webkit-details-marker]:hidden">
        <span className="flex items-center gap-2">
          <span className="text-sm font-semibold">
            Week <span className="num font-mono">{w.week}</span>
          </span>
          <span className="num min-w-0 flex-1 truncate font-mono text-xs text-muted-foreground">{tallyLine(w)}</span>
          <ChevronRightIcon
            className="size-4 shrink-0 text-muted-foreground transition-transform duration-150 ease-out group-open/w:rotate-90 motion-reduce:transition-none"
            aria-hidden
          />
        </span>
        <TallyBar done={done} retry={failed} skipped={missed} />
      </summary>
      <div className="flex flex-col gap-3 border-t pb-3">
        <ul className="flex flex-col divide-y border-b">
          {w.blocks.map((b, i) => (
            <BlockRow key={b.topic + i} b={b} sid={sid} />
          ))}
        </ul>
        {changed && w.summary.why.length > 0 && (
          <div className="flex flex-col gap-1 px-3 text-sm">
            <p className="text-xs font-medium">How your plan changed after this week</p>
            <ul className="ml-4 list-disc text-xs text-muted-foreground">
              {w.summary.why.map((s, i) => (
                <li key={i}>{s}</li>
              ))}
            </ul>
          </div>
        )}
      </div>
    </details>
  )
}

/** Finished weeks, newest first. Renders nothing until there is at least one. */
export function PastWeeks({ sid }: { sid: string }) {
  const { data } = useApi<PastWeeksT>(`students/${sid}/plan/past`, { refreshOnFocus: true })
  const weeks = data?.weeks ?? []
  if (!weeks.length) return null
  return (
    <section aria-labelledby="past-h" className="flex flex-col gap-2">
      <h2 id="past-h" className="text-sm font-semibold">
        Past weeks
      </h2>
      {weeks.map((w, i) => (
        <WeekCard key={`${w.week}-${w.start_day}`} w={w} sid={sid} open={i === 0} />
      ))}
    </section>
  )
}
