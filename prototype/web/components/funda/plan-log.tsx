"use client"

import * as React from "react"
import { toast } from "sonner"

import { Badge } from "@/components/ui/badge"
import { Button } from "@/components/ui/button"
import { Empty, EmptyDescription, EmptyHeader, EmptyTitle } from "@/components/ui/empty"
import { ChangeCard } from "@/components/funda/change-card"
import { ErrorState, Loading } from "@/components/funda/states"
import { useRunAction } from "@/components/funda/actions"
import { post, type PlanLogEntry } from "@/lib/api"
import { COPY } from "@/lib/copy"
import { useApi } from "@/lib/use-api"

const C = COPY.changes

type LogOut = { entries: PlanLogEntry[]; more: boolean }

/** Every plan change with who, what and why (PLAN-06), changes from answers grouped by day, and Put it back where
 *  a change can be undone (Part 4 §4.7.3, §4.7.4). The ChangeCard is the expanded view of an entry. */
export function PlanLog({ sid }: { sid: string }) {
  const { data, error, reload } = useApi<LogOut>(`students/${sid}/plan-log?limit=40`)
  if (error) return <ErrorState error={error} onRetry={reload} />
  if (!data) return <Loading step="Reading the plan's history…" />
  if (!data.entries.length)
    return (
      <Empty>
        <EmptyHeader>
          <EmptyTitle>{C.logEmpty}</EmptyTitle>
          <EmptyDescription>Every change to your plan shows here, with who made it and why.</EmptyDescription>
        </EmptyHeader>
      </Empty>
    )
  // consecutive evidence entries from the same day fold into one row
  const blocks: { key: string; items: PlanLogEntry[] }[] = []
  for (const e of data.entries) {
    const last = blocks[blocks.length - 1]
    if (e.group && last && last.items[0].group === e.group) last.items.push(e)
    else blocks.push({ key: `${e.version}`, items: [e] })
  }
  return (
    <ol className="flex flex-col gap-3">
      {blocks.map((b, i) =>
        b.items.length > 1 ? (
          <li key={b.key}>
            <Group items={b.items} sid={sid} onDone={reload} />
          </li>
        ) : (
          <li key={b.key}>
            <Entry e={b.items[0]} sid={sid} onDone={reload} newest={i < 3} />
          </li>
        )
      )}
    </ol>
  )
}

function Group({ items, sid, onDone }: { items: PlanLogEntry[]; sid: string; onDone: () => void }) {
  const [open, setOpen] = React.useState(false)
  return (
    <div className="rounded-lg border p-3">
      <button type="button" className="flex w-full items-center justify-between text-left" onClick={() => setOpen((v) => !v)}
              aria-expanded={open}>
        <span className="text-sm font-medium">{C.group(items.length)}</span>
        <span className="text-xs text-muted-foreground">{items[0].who}</span>
      </button>
      {open && (
        <ol className="mt-3 flex flex-col gap-3">
          {items.map((e) => (
            <li key={e.version}>
              <Entry e={e} sid={sid} onDone={onDone} newest={false} />
            </li>
          ))}
        </ol>
      )}
    </div>
  )
}

function Entry({ e, sid, onDone, newest }: { e: PlanLogEntry; sid: string; onDone: () => void; newest: boolean }) {
  const run = useRunAction()
  const [expanded, setExpanded] = React.useState(false)
  const status =
    e.status === "put_back" ? C.alreadyBack : e.status === "changed_again" ? C.changedAgain : null
  return (
    <div className="flex flex-col gap-2 rounded-lg border p-3" data-ai-id={`plan.change.${e.version}`}>
      <div className="flex flex-wrap items-baseline justify-between gap-2">
        <p className="text-sm font-medium">{e.what}</p>
        <span className="text-xs text-muted-foreground">
          {e.who} · v{e.version}
        </span>
      </div>
      {e.why && <p className="text-sm text-muted-foreground">{e.why}</p>}
      {!!e.effects.length && <p className="text-xs text-muted-foreground">{e.effects.join(" · ")}</p>}
      <div className="flex flex-wrap items-center gap-2">
        {status && <Badge variant="outline">{status}</Badge>}
        {e.can_put_back && (
          <Button size="sm" variant="outline" onClick={async () => { await run({ type: "undo", label: C.putBackButton, payload: { version: String(e.version) } }); onDone() }}>
            {C.putBackButton}
          </Button>
        )}
        {!e.can_put_back && e.why_not && !status && <span className="text-xs text-muted-foreground">{e.why_not}</span>}
        {e.evidence && !e.objection && (
          <Button
            size="sm"
            variant="ghost"
            onClick={async () => {
              const note = window.prompt(C.objection + "? Tell us what's wrong (optional).") ?? undefined
              await post(`students/${sid}/plan-log/${e.version}/object`, { note })
              toast.success(C.objectionSent)
              onDone()
            }}
          >
            {C.objection}
          </Button>
        )}
        {e.objection && <Badge variant="secondary">{C.objectionSent}</Badge>}
        <Button size="sm" variant="link" className="px-0" onClick={() => setExpanded((v) => !v)} aria-expanded={expanded}>
          {expanded ? "Hide details" : "Details"}
        </Button>
      </div>
      {expanded && <ChangeCard change={{ ...e.change, pending_words: newest && e.change.pending_words }} />}
    </div>
  )
}
