"use client"

import * as React from "react"

import type { Student } from "@/lib/api"

/** Where the student is, sent with each turn (Part 2 §2.3). The server checks every field against its records
 *  and drops what doesn't match; what the screen shows, it reads from its own records. */
export type DockContext = {
  screen: "today" | "plan" | "practise" | "you" | "start" | "board" | string
  topic?: string
  item_id?: string
  view?: "path" | "semester" | "week" | "history" | string // plan tab
  step?: { n: number; of: number } // practice or lesson position
  open_change?: number // plan version of the change card on screen
  minutes?: number // time the student picked on the desk
}

type Ctx = {
  sid: string
  student: Student | undefined
  dockOpen: boolean
  setDockOpen: (v: boolean) => void
  /** Open the Professor with a question already sent, e.g. "Why did my plan change?" */
  ask: (text: string) => void
  pending: string | null
  clearPending: () => void
  context: DockContext
  setContext: (c: DockContext) => void
  /** Part 9 §9.4: the dock folded away because the Professor moved the screen; a "Back to chat" chip shows */
  movedAway: boolean
  setMovedAway: (v: boolean) => void
}

const StudentCtx = React.createContext<Ctx | null>(null)

export function StudentProvider({
  sid,
  student,
  children,
}: {
  sid: string
  student: Student | undefined
  children: React.ReactNode
}) {
  const [dockOpen, setDockOpen] = React.useState(false)
  const [pending, setPending] = React.useState<string | null>(null)
  const [context, setContext] = React.useState<DockContext>({ screen: "today" })
  const [movedAway, setMovedAway] = React.useState(false)
  const value = React.useMemo<Ctx>(
    () => ({
      sid,
      student,
      dockOpen,
      setDockOpen,
      ask: (text) => {
        setPending(text)
        setDockOpen(true)
      },
      pending,
      clearPending: () => setPending(null),
      context,
      setContext,
      movedAway,
      setMovedAway,
    }),
    [sid, student, dockOpen, pending, context, movedAway]
  )
  return <StudentCtx.Provider value={value}>{children}</StudentCtx.Provider>
}

export function useStudent() {
  const c = React.useContext(StudentCtx)
  if (!c) throw new Error("useStudent outside StudentProvider")
  return c
}

/** Each screen tells the Professor where the student is, so "explain this" means this topic. */
export function useDockContext(c: DockContext) {
  const { setContext } = useStudent()
  const key = `${c.screen}|${c.topic ?? ""}|${c.item_id ?? ""}|${c.view ?? ""}|${c.step?.n ?? ""}/${c.step?.of ?? ""}|${c.open_change ?? ""}|${c.minutes ?? ""}`
  React.useEffect(() => {
    setContext(c)
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [key])
}
