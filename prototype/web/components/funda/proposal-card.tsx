"use client"

// A plan change the Professor proposes, shown as a card in the chat: what moves, then Accept or Reject. Nothing in the
// plan changes until the student taps Accept (TIER-2, Part 4 §4.3). The pattern is a suggested edit with a diff, as in
// code review tools: the change is visible before it happens, and the decision stays on the card afterwards.

import * as React from "react"
import { CheckIcon, ClockIcon, MinusIcon, MoveRightIcon, PlusIcon, Undo2Icon, XIcon } from "lucide-react"

import { Badge } from "@/components/ui/badge"
import { Button } from "@/components/ui/button"
import { Spinner } from "@/components/ui/spinner"
import type { ProposalCard } from "@/lib/api"
import { COPY } from "@/lib/copy"
import { cn } from "@/lib/utils"

export type ChangeState =
  | { state: "waiting" }
  | { state: "working" }
  | { state: "applied"; version?: number; changed?: boolean }
  | { state: "rejected"; reason?: string }
  | { state: "stale" }
  | { state: "closed" } // decided earlier, in another tab or before a reload

const C = COPY.proposalCard

export function ProposalCardView({
  p,
  status,
  focused,
  onAccept,
  onReject,
  onMore,
  onUndo,
}: {
  p: ProposalCard
  status: ChangeState
  focused?: boolean
  onAccept: () => void
  onReject: (reason: string) => void
  onMore: () => void
  onUndo: (version: number) => void
}) {
  const [picking, setPicking] = React.useState(false)
  const rows = [
    ...p.preview.removed.map((t) => ({ k: "out" as const, t })),
    ...p.preview.added.map((t) => ({ k: "in" as const, t })),
    ...p.preview.moved.map((t) => ({ k: "moves" as const, t })),
  ]
  const s = status.state

  return (
    <section
      aria-label={C.title}
      data-change-state={s}
      className={cn(
        "w-full max-w-md rounded-xl border bg-card text-card-foreground shadow-sm transition-shadow",
        s === "waiting" && "border-primary/40",
        focused && "ring-2 ring-primary ring-offset-2"
      )}
    >
      <header className="flex items-center gap-2 border-b px-3 py-2">
        <span className="text-sm font-medium">{C.title}</span>
        <StatusBadge status={status} />
      </header>

      <div className="flex flex-col gap-2 px-3 py-2.5 text-sm">
        <p>{p.reason}</p>
        {(rows.length > 0 || !!p.preview.week_changes) && (
          <ul className="flex flex-col gap-1 rounded-md bg-muted/50 p-2 text-xs">
            {rows.slice(0, 6).map((r) => (
              <li key={`${r.k}-${r.t}`} className="flex items-start gap-1.5">
                {r.k === "out" && <MinusIcon aria-hidden className="mt-0.5 size-3 shrink-0 text-destructive" />}
                {r.k === "in" && <PlusIcon aria-hidden className="mt-0.5 size-3 shrink-0 text-emerald-600 dark:text-emerald-400" />}
                {r.k === "moves" && <MoveRightIcon aria-hidden className="mt-0.5 size-3 shrink-0 text-muted-foreground" />}
                <span>
                  <span className="sr-only">{C.row[r.k]}: </span>
                  {r.t}
                </span>
              </li>
            ))}
            {rows.length > 6 && <li className="text-muted-foreground">{C.more(rows.length - 6)}</li>}
            {!!p.preview.week_changes && <li className="text-muted-foreground">{C.week(p.preview.week_changes)}</li>}
          </ul>
        )}
        {!!p.surprise_words && <p className="text-xs text-muted-foreground">{p.surprise_words}</p>}
      </div>

      <footer className="flex flex-wrap items-center gap-2 border-t px-3 py-2">
        {(s === "waiting" || s === "working") && !picking && (
          <>
            <Button size="sm" onClick={onAccept} disabled={s === "working"}>
              {s === "working" ? <Spinner /> : <CheckIcon />} {COPY.changes.approve}
            </Button>
            <Button size="sm" variant="outline" onClick={() => setPicking(true)} disabled={s === "working"}>
              <XIcon /> {COPY.changes.notThis}
            </Button>
            <Button size="sm" variant="ghost" className="ml-auto" onClick={onMore} disabled={s === "working"}>
              {COPY.changes.tellMore}
            </Button>
          </>
        )}
        {s === "waiting" && picking && (
          <div role="group" aria-label={C.why} className="flex w-full flex-col gap-1.5">
            <span className="text-xs text-muted-foreground">{C.why}</span>
            <div className="flex flex-wrap gap-1.5">
              {Object.entries(COPY.changes.reasons).map(([k, label]) => (
                <Button key={k} size="sm" variant="outline" onClick={() => onReject(k)}>
                  {label}
                </Button>
              ))}
              <Button size="sm" variant="ghost" onClick={() => setPicking(false)}>
                {C.keep}
              </Button>
            </div>
          </div>
        )}
        {s === "applied" && (
          <>
            <span className="text-xs text-muted-foreground">
              {status.changed === false ? C.nothing : status.version ? C.appliedIn(status.version) : C.applied}
            </span>
            {!!status.version && status.changed !== false && (
              <Button size="sm" variant="outline" className="ml-auto" onClick={() => onUndo(status.version as number)}>
                <Undo2Icon /> {COPY.changes.undo}
              </Button>
            )}
          </>
        )}
        {s === "rejected" && (
          <span className="text-xs text-muted-foreground">
            {status.reason ? C.rejectedFor(COPY.changes.reasons[status.reason] ?? status.reason) : C.rejected}
          </span>
        )}
        {s === "stale" && <span className="text-xs text-muted-foreground">{COPY.changes.stale}</span>}
        {s === "closed" && <span className="text-xs text-muted-foreground">{C.closed}</span>}
      </footer>
    </section>
  )
}

function StatusBadge({ status }: { status: ChangeState }) {
  const s = status.state
  if (s === "waiting" || s === "working")
    return (
      <Badge variant="outline" className="ml-auto border-primary/40 text-primary">
        <ClockIcon /> {C.badge.waiting}
      </Badge>
    )
  if (s === "applied")
    return (
      <Badge variant="secondary" className="ml-auto text-emerald-700 dark:text-emerald-400">
        <CheckIcon /> {C.badge.applied}
      </Badge>
    )
  if (s === "rejected")
    return (
      <Badge variant="secondary" className="ml-auto">
        <XIcon /> {C.badge.rejected}
      </Badge>
    )
  return (
    <Badge variant="outline" className="ml-auto text-muted-foreground">
      {s === "stale" ? C.badge.stale : C.badge.closed}
    </Badge>
  )
}
