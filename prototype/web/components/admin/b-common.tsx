"use client"

// Small pieces shared by the Try and Measure pages: the page head (label + question + the API's one plain line),
// the tag pill, a status word with an icon (never colour alone), and a visibility-aware poll.

import * as React from "react"
import { CheckCircle2Icon, CircleDashedIcon, MinusCircleIcon, XCircleIcon } from "lucide-react"

import { ADMIN_ROUTES } from "@/components/admin/nav"

export function PageHead({ href, line, tag }: { href: string; line?: string | null; tag?: string }) {
  const r = ADMIN_ROUTES.find((x) => x.href === href)
  return (
    <header className="flex flex-col gap-1">
      <h1 className="text-3xl font-semibold text-balance">{r?.label}</h1>
      <p className="text-sm text-muted-foreground text-pretty">{r?.question}</p>
      {line && (
        <p className="mt-2 flex flex-wrap items-start gap-2 text-sm text-pretty">
          {tag && <TagPill tag={tag} />}
          <span className="min-w-0 flex-1 basis-60">{line}</span>
        </p>
      )}
    </header>
  )
}

export function TagPill({ tag }: { tag: string }) {
  return <span className="shrink-0 rounded-full bg-muted px-2 py-0.5 text-xs text-muted-foreground">{tag}</span>
}

export type Verdict = "pass" | "fail" | "unchecked" | "pending"
const VERDICT = {
  pass: { word: "Passed", Icon: CheckCircle2Icon, cls: "text-foreground" },
  fail: { word: "Failed", Icon: XCircleIcon, cls: "text-destructive" },
  unchecked: { word: "Not checked", Icon: MinusCircleIcon, cls: "text-muted-foreground" },
  pending: { word: "Not run yet", Icon: CircleDashedIcon, cls: "text-muted-foreground" },
} as const

export function VerdictLabel({ v, word }: { v: Verdict; word?: string }) {
  const { word: w, Icon, cls } = VERDICT[v]
  return (
    <span className={`inline-flex items-center gap-1.5 text-sm font-medium ${cls}`}>
      <Icon aria-hidden className="size-4 shrink-0" />
      {word ?? w}
    </span>
  )
}

/** Wide tables scroll inside their own box, never the page. */
export function TableBox({ children, label }: { children: React.ReactNode; label: string }) {
  return (
    <div className="overflow-x-auto rounded-lg border" role="region" aria-label={label} tabIndex={0}>
      <table className="w-full border-collapse text-sm tabular-nums">{children}</table>
    </div>
  )
}
export const th = "px-3 py-2 text-left text-xs font-medium whitespace-nowrap text-muted-foreground bg-muted/50"
export const td = "px-3 py-2 align-top border-t"

/** Calls `tick` every `ms` while `on` and the tab is visible (the console's polling rule). */
export function usePoll(on: boolean, tick: () => void, ms = 5000) {
  const ref = React.useRef(tick)
  React.useEffect(() => {
    ref.current = tick
  })
  React.useEffect(() => {
    if (!on) return
    const id = setInterval(() => {
      if (document.visibilityState === "visible") ref.current()
    }, ms)
    return () => clearInterval(id)
  }, [on, ms])
}

export function Section({ title, hint, children }: { title: string; hint?: string; children: React.ReactNode }) {
  return (
    <section className="flex flex-col gap-3 rounded-xl border bg-card p-4">
      <div className="flex flex-col gap-0.5">
        <h2 className="font-heading text-lg">{title}</h2>
        {hint && <p className="text-xs text-muted-foreground">{hint}</p>}
      </div>
      {children}
    </section>
  )
}
