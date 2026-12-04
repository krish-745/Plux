"use client"

import { useRouter } from "next/navigation"
import { toast } from "sonner"

import { isScreenAction, runScreenAction } from "@/lib/copilot/registry"
import { announce, ANNOUNCE_MS } from "@/lib/copilot/announce"
import { COUNTDOWN_MS } from "@/lib/copilot/levels"

import { post, type Action, type Change } from "@/lib/api"
import { refreshAll } from "@/lib/use-api"
import { isWide } from "@/lib/use-wide"
import { COPY } from "@/lib/copy"
import { useStudent } from "@/components/funda/student-context"

type CommandOut = { changed?: boolean; version?: number; change?: Change | null; undo?: { version: number } | null }
type ProposalOut = { status: string; id?: number; version?: number; changed?: boolean; blocked_by?: string; stale?: number }

/** Where the student was before the Professor's last page move (tapped, said or auto), so "close it" goes back
 *  there. One per tab, reset on reload; a navigation memory only, never a plan change. */
let lastFrom: string | null = null
const here = () => window.location.pathname + window.location.search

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

  /** On a wide screen the dock is a side panel and stays open while the page changes beside it; on a narrow one it
   *  folds so the page can be seen. */
  const fold = () => {
    if (!isWide()) setDockOpen(false)
  }

  return async function run(a: Action): Promise<unknown> {
    const p = a.payload ?? {}
    if (isScreenAction(a.type)) {
      // Part 9 §9.3: a move the screen declared, checked again here; it only changes the view
      fold()
      if (!(await runScreenAction(a))) toast(COPY.copilot.notHere)
      return
    }
    switch (a.type) {
      case "practise":
        fold()
        lastFrom = here()
        router.push(`/s/${sid}/practise/${p.topic}`)
        return
      case "open":
        fold()
        lastFrom = here()
        router.push(a.target === "today" || !a.target ? `/s/${sid}` : `/s/${sid}/${a.target}`)
        return
      case "close": {
        // "close it": back to the page before the Professor's move; without one, the browser's own Back
        const to = lastFrom
        lastFrom = null
        fold()
        if (to && to !== here()) router.push(to, { scroll: false })
        else router.back()
        return
      }
      case "back":
        setDockOpen(false) // "back" means: close the chat and carry on with the page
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
          return { status: "declined" }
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

/** After a route change, ease the new page in (≈220 ms, transform and opacity only) so the move reads as caused by
 *  the announcement. Nothing under reduced motion. */
function arrive() {
  if (typeof window === "undefined" || window.matchMedia?.("(prefers-reduced-motion: reduce)").matches) return
  window.setTimeout(() => {
    document.querySelector("main")?.animate(
      [{ opacity: 0.35, transform: "translateY(6px)" }, { opacity: 1, transform: "none" }],
      { duration: 220, easing: "ease-out" }
    )
  }, 60)
}

/** A screen move the student asked for, by a tap on Open or by saying "open it" (2026-11-30): the pill says what
 *  is about to open, then it opens after ANNOUNCE_MS unless cancelled. Resolves true if it moved. */
export function useMove() {
  const run = useRunAction()
  return async function move(a: Action): Promise<boolean> {
    if (!(await announce(a, ANNOUNCE_MS))) return false
    await run(a)
    arrive()
    return true
  }
}

/** Part 9 §9.2 and §9.4: run one view-only move without a tap. The reply's text is already on screen; a toast says
 *  what moved and carries Undo, which returns to the previous route and scroll position (a navigation undo only, not
 *  the plan put-back of §4.7.4). On a narrow screen the dock folds to a "Back to chat" chip. Runs only when the
 *  student turned "open things without asking" on, after a countdown they can cancel. */
export function useAutoMove() {
  const router = useRouter()
  const { setDockOpen, setMovedAway } = useStudent()
  const run = useRunAction()

  /** `stillOk` is checked again when the countdown ends (the student may have started typing). Resolves true if it
   *  moved. */
  return async function autoMove(a: Action, stillOk: () => boolean = () => true): Promise<boolean> {
    if (!(await announce(a, COUNTDOWN_MS, true)) || !stillOk()) return false
    const from = { url: window.location.pathname + window.location.search, y: window.scrollY }
    await run(a)
    arrive()
    if (!isWide()) {
      setDockOpen(false)
      setMovedAway(true)
    }
    toast(COPY.copilot.moved[a.type] ?? COPY.copilot.moved.open, {
      duration: 8000,
      action: {
        label: COPY.copilot.undo,
        onClick: () => {
          const here = window.location.pathname + window.location.search
          if (here !== from.url) router.push(from.url, { scroll: false })
          // after the route renders, put the scroll back where it was
          let tries = 0
          const back = () => {
            window.scrollTo({ top: from.y })
            if (Math.abs(window.scrollY - from.y) > 2 && tries++ < 60) window.setTimeout(back, 50) // up to 3 s: the page may still be loading
          }
          window.setTimeout(back, 50)
        },
      },
    })
    return true
  }
}
