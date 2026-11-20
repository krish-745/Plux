"use client"

import * as React from "react"
import Link from "next/link"
import { ArrowRightIcon, InfoIcon } from "lucide-react"

import { Badge } from "@/components/ui/badge"
import { Button } from "@/components/ui/button"
import { Tooltip, TooltipContent, TooltipTrigger } from "@/components/ui/tooltip"
import { NEXT_LABEL, nextStepHref, type Digest } from "@/lib/admin-a"

/** Page head: the question, the one plain line from the API, and the tag + count. */
export function PageHead({ title, line, tag, count, children }: { title: string; line?: string; tag?: string; count?: number; children?: React.ReactNode }) {
  return (
    <header className="flex flex-col gap-1.5">
      <div className="flex flex-wrap items-center gap-2">
        <h1 className="font-heading text-2xl font-semibold sm:text-3xl">{title}</h1>
        {tag && <Badge variant="secondary">{tag}</Badge>}
        {count !== undefined && <span className="text-xs text-muted-foreground tabular-nums">{count} students</span>}
      </div>
      {line && <p className="max-w-3xl text-sm text-muted-foreground">{line}</p>}
      {children}
    </header>
  )
}

export function Section({ title, hint, children, id, className }: { title: string; hint?: string; children: React.ReactNode; id?: string; className?: string }) {
  return (
    <section id={id} className={"flex min-w-0 scroll-mt-20 flex-col gap-3 rounded-xl border bg-card p-4 " + (className ?? "")}>
      <div className="flex flex-col gap-0.5">
        <h2 className="font-heading text-lg font-semibold">{title}</h2>
        {hint && <p className="text-xs text-muted-foreground">{hint}</p>}
      </div>
      {children}
    </section>
  )
}

/** A short explanation that lives in a tooltip, with a real button so keyboards reach it. */
export function Tip({ text, label = "What is this?" }: { text: string; label?: string }) {
  return (
    <Tooltip>
      <TooltipTrigger render={<button type="button" aria-label={label} className="inline-grid size-5 place-items-center rounded-full text-muted-foreground hover:text-foreground" />}>
        <InfoIcon className="size-3.5" />
      </TooltipTrigger>
      <TooltipContent className="max-w-64">{text}</TooltipContent>
    </Tooltip>
  )
}

export function NotRecorded({ why }: { why?: string }) {
  return (
    <span className="text-muted-foreground">
      not recorded{why ? <span className="text-xs"> ({why})</span> : null}
    </span>
  )
}

/** The summary card: headline, points, a button for the next step, and the small label saying who wrote it. */
export function DigestCard({ digest, sid, title }: { digest: Digest; sid?: string; title: string }) {
  const href = nextStepHref(digest.next_step, sid)
  const label = digest.allowed.find((a) => a.id === digest.next_step)?.label ?? NEXT_LABEL[digest.next_step]
  return (
    <section className="flex flex-col gap-2 rounded-xl border bg-card p-4">
      <h2 className="font-heading text-lg font-semibold">{title}</h2>
      <p className="text-sm font-medium">{digest.headline}</p>
      {digest.points.length > 0 && (
        <ul className="ml-4 flex list-disc flex-col gap-1 text-sm text-muted-foreground">
          {digest.points.map((p, i) => (
            <li key={i}>{p}</li>
          ))}
        </ul>
      )}
      <div className="flex flex-wrap items-center gap-3">
        {href && label ? (
          <Button nativeButton={false} size="sm" variant="outline" render={<Link href={href} />}>
            {label}
            <ArrowRightIcon data-icon="inline-end" />
          </Button>
        ) : (
          <span className="text-sm text-muted-foreground">Nothing to do right now.</span>
        )}
        {digest.why && <span className="text-xs text-muted-foreground">{digest.why}</span>}
      </div>
      <p className="text-[11px] text-muted-foreground">{digest.label}</p>
    </section>
  )
}

/** Small bar for a share 0..1 (status is also written as text beside it). */
export function ShareBar({ share, className }: { share: number | null; className?: string }) {
  return (
    <span className={"relative inline-block h-2.5 w-full overflow-hidden rounded-[4px] bg-muted " + (className ?? "")} aria-hidden>
      <span className="absolute inset-y-0 left-0 rounded-[4px]" style={{ width: `${Math.round((share ?? 0) * 100)}%`, background: "var(--viz-1)" }} />
    </span>
  )
}

export function Empty({ children }: { children: React.ReactNode }) {
  return <p className="rounded-lg border border-dashed p-4 text-sm text-muted-foreground">{children}</p>
}

/** A table that scrolls inside its own box on phones. */
export function TableBox({ children }: { children: React.ReactNode }) {
  return (
    <div className="max-w-full overflow-x-auto rounded-lg border">
      <table className="w-full min-w-max border-collapse text-sm tabular-nums">{children}</table>
    </div>
  )
}
export const th = "bg-muted px-2.5 py-1.5 text-left text-xs font-medium whitespace-nowrap"
export const td = "border-t px-2.5 py-1.5 align-top"

/** Pull an error sentence out of a thrown error for an inline field message. */
export const msgOf = (e: unknown) => (e instanceof Error ? e.message : "Something went wrong.")
