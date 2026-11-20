"use client"

import { useRouter } from "next/navigation"
import { toast } from "sonner"

import { post, type Action, type Change } from "@/lib/api"
import { refreshAll } from "@/lib/use-api"
import { COPY } from "@/lib/copy"
import { useStudent } from "@/components/funda/student-context"

type CommandOut = { changed?: boolean; version?: number; change?: Change | null; undo?: { version: number } | null }
type ProposalOut = { status: string; id?: number; version?: number; changed?: boolean; blocked_by?: string; stale?: number }

/** What a tapped action does. Anything that changes the plan is a student tap on Approve; the Professor never
 *  changes the plan by itself (PrototypePlan_v1 section 4.3). */
export function useRunAction() {
  const router = useRouter()
  const { sid, setDockOpen, ask } = useStudent()

  /** Part 4 §4.7.4: Undo is a put-back, a new forward change. It may come back as a card to approve. */
  async function putBack(version: number | string) {
    const id = toast.loading(COPY.changes.puttingBack)
    try {
      const out = await post<ProposalOut>(`students/${sid}/plan-log/${version}/put-back`)
      refreshAll()
      if (out.status === "applied") toast.success(COPY.changes.putBack, { id })
      else if (out.status === "proposed" && out.id)
        toast(COPY.changes.putBackNeedsOk, {
          id,
          duration: Infinity,
          action: { label: COPY.changes.approve, onClick: () => approve(out.id as number) },
        })
      else toast.error(out.blocked_by ?? COPY.changes.cantPutBack, { id })
    } catch (e) {
      toast.error((e as Error).message, { id })
    }
  }

  async function approve(pid: number | string) {
    const id = toast.loading("Re-planning…")
    try {
      const out = await post<ProposalOut>(`students/${sid}/proposals/${pid}/approve`)
      refreshAll()
      if (out.status === "applied")
        toast.success(out.changed ? `Done. Your plan is now version ${out.version}.` : "Nothing needed to change.", {
          id,
          duration: out.changed ? Infinity : undefined, // a toast that carries an action stays until dismissed
          action: out.changed && out.version ? { label: COPY.changes.undo, onClick: () => putBack(out.version as number) } : undefined,
        })
      else if (out.stale) toast(COPY.changes.stale, { id })
      else toast.error(out.blocked_by ?? COPY.changes.cantApply, { id })
      return out
    } catch (e) {
      toast.error((e as Error).message, { id })
    }
  }

  async function command(path: string, body: unknown, done: string) {
    const id = toast.loading("Re-planning…")
    try {
      const out = await post<CommandOut>(`students/${sid}/${path}`, body)
      refreshAll()
      const undoV = out.undo?.version
      toast.success(out.changed ? `${done} Your plan is now version ${out.version}.` : "Nothing needed to change.", {
        id,
        duration: undoV ? Infinity : undefined,
        action: undoV
          ? { label: COPY.changes.undo, onClick: () => putBack(undoV) }
          : out.changed
            ? { label: "See the change", onClick: () => router.push(`/s/${sid}/plan?tab=history`) }
            : undefined,
      })
      return out
    } catch (e) {
      toast.error((e as Error).message, { id })
    }
  }

  return async function run(a: Action) {
    const p = a.payload ?? {}
    switch (a.type) {
      case "practise":
        setDockOpen(false)
        router.push(`/s/${sid}/practise/${p.topic}`)
        return
      case "open":
        setDockOpen(false)
        router.push(a.target === "today" || !a.target ? `/s/${sid}` : `/s/${sid}/${a.target}`)
        return
      case "back":
        setDockOpen(false)
        return
      case "reject_course":
        return command("reject-course", { code: p.code }, `Dropped ${p.code}.`)
      case "change_goal":
        return command("goal", { goal_id: p.goal_id }, "Goal switched.")
      case "choose_goal":
        // Picking from a list still goes through a confirm step in the Professor.
        ask(`I want to switch my goal to ${a.label}`)
        return
      case "choose_option":
        return command("options/choose", { choice: p.choice, topic: p.topic }, "Done.")
      case "approve_proposal":
        return approve(p.id)
      case "decline_proposal":
        try {
          await post(`students/${sid}/proposals/${p.id}/decline`, { reason: p.reason ?? "something_else" })
          refreshAll()
          toast.success(COPY.changes.declined)
        } catch (e) {
          toast.error((e as Error).message)
        }
        return
      case "undo":
        return putBack(p.version)
      case "ask":
        ask(p.text ?? a.label)
        return
      case "dismiss":
      default:
        return
    }
  }
}
