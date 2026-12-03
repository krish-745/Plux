"use client"

import { useRouter } from "next/navigation"
import { toast } from "sonner"

import { post, type Action, type Change } from "@/lib/api"
import { refreshAll } from "@/lib/use-api"
import { useStudent } from "@/components/funda/student-context"

type CommandOut = { changed?: boolean; version?: number; change?: Change | null }

/** What a tapped action does. Anything that changes the plan is a student tap on Approve; the Professor never
 *  changes the plan by itself (PrototypePlan_v1 section 4.3). */
export function useRunAction() {
  const router = useRouter()
  const { sid, setDockOpen, ask } = useStudent()

  async function command(path: string, body: unknown, done: string) {
    const id = toast.loading("Re-planning…")
    try {
      const out = await post<CommandOut>(`students/${sid}/${path}`, body)
      refreshAll()
      toast.success(out.changed ? `${done} Your plan is now version ${out.version}.` : "Nothing needed to change.", {
        id,
        action: out.changed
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
      case "dismiss":
      default:
        return
    }
  }
}
