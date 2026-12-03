"use client"

// Plan changes waiting for the student, at the top of the Plan screen, in the style of a "needs your review" list.
// The same card as in the chat: what moves, then Accept or Reject. A decided card stays on screen with its result
// until the page is left, so the student sees what their tap did.

import * as React from "react"

import { useRunAction } from "@/components/funda/actions"
import { ProposalCardView, type ChangeState } from "@/components/funda/proposal-card"
import { useStudent } from "@/components/funda/student-context"
import type { ProposalCard } from "@/lib/api"
import { COPY } from "@/lib/copy"
import { useApi } from "@/lib/use-api"

type Out = { status?: string; version?: number; changed?: boolean; stale?: number } | undefined

export function PendingChanges() {
  const { sid, ask } = useStudent()
  const run = useRunAction()
  const open = useApi<ProposalCard[]>(`students/${sid}/proposals`)
  const [decided, setDecided] = React.useState<Record<number, { p: ProposalCard; status: ChangeState }>>({})

  const waiting = (open.data ?? []).filter((p) => !decided[p.id])
  const cards = [...waiting.map((p) => ({ p, status: { state: "waiting" } as ChangeState })), ...Object.values(decided)]
  if (!cards.length) return null
  const set = (p: ProposalCard, status: ChangeState) => setDecided((d) => ({ ...d, [p.id]: { p, status } }))

  return (
    <section aria-labelledby="pending-h" className="flex flex-col gap-2" data-ai-id="plan.pending">
      {!!waiting.length && (
        <h2 id="pending-h" className="text-sm font-medium" aria-live="polite">
          {COPY.proposalCard.banner(waiting.length)}
        </h2>
      )}
      {cards.map(({ p, status }) => (
        <ProposalCardView
          key={p.id}
          p={p}
          status={status}
          onAccept={async () => {
            set(p, { state: "working" })
            const out = (await run({ type: "approve_proposal", label: COPY.changes.approve, payload: { id: String(p.id) } })) as Out
            if (out?.status === "applied") set(p, { state: "applied", version: out.version, changed: out.changed })
            else if (out?.stale) set(p, { state: "stale" })
            else setDecided(({ [p.id]: _, ...rest }) => (void _, rest))
          }}
          onReject={async (reason) => {
            set(p, { state: "working" })
            const out = await run({ type: "decline_proposal", label: COPY.changes.notThis, payload: { id: String(p.id), reason } })
            if (out) set(p, { state: "rejected", reason })
            else setDecided(({ [p.id]: _, ...rest }) => (void _, rest))
          }}
          onMore={() => ask("Tell me more about this change")}
          onUndo={(v) => void run({ type: "undo", label: COPY.changes.undo, payload: { version: String(v) } })}
        />
      ))}
    </section>
  )
}
