"use client"

import * as React from "react"

import type { Student } from "@/lib/api"

export type DockContext = { screen: string; topic?: string; item_id?: string }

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
    }),
    [sid, student, dockOpen, pending, context]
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
  const key = `${c.screen}|${c.topic ?? ""}|${c.item_id ?? ""}`
  React.useEffect(() => {
    setContext(c)
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [key])
}
