"use client"

import * as React from "react"
import { BookOpenIcon, ExternalLinkIcon, FileTextIcon, SparklesIcon } from "lucide-react"

import { Button } from "@/components/ui/button"
import { Dialog, DialogClose, DialogContent, DialogDescription, DialogFooter, DialogHeader, DialogTitle, DialogTrigger } from "@/components/ui/dialog"
import type { Source } from "@/lib/api"
import { KIND_WORDS, SOURCE_COPY as C } from "@/lib/source-copy"
import { cn } from "@/lib/utils"

function chipText(s: Source, prefix?: string) {
  if (!s.recorded) return C.notRecorded
  if (prefix) return `${prefix} ${s.label}`
  // Past papers read "From ESE 2023 · CS201 · Q4". Notes and AI-made questions already say what they are.
  return s.kind === "pyq" || s.kind === "tutorial" || s.kind === "assignment" ? `${C.from} ${s.label}` : s.label
}

function Row({ k, v }: { k: string; v: React.ReactNode }) {
  return (
    <div className="flex justify-between gap-4 text-sm">
      <dt className="text-muted-foreground">{k}</dt>
      <dd className="num text-right">{v}</dd>
    </div>
  )
}

function Details({ s }: { s: Source }) {
  const pages = s.pages.length ? `${s.pages[0]}${s.pages.length > 1 ? `–${s.pages[s.pages.length - 1]}` : ""}` : null
  if (!s.recorded) return <p className="text-sm text-muted-foreground">{C.notRecordedNote}</p>
  return (
    <div className="flex flex-col gap-3">
      <dl className="flex flex-col gap-1.5">
        <Row k="Kind" v={KIND_WORDS[s.kind] ?? s.kind} />
        {s.course_code && <Row k={C.course} v={s.course_code} />}
        {s.exam && <Row k="Exam" v={`${s.exam}${s.year ? ` ${s.year}` : ""}`} />}
        {!s.exam && s.year && <Row k="Year" v={s.year} />}
        {s.number && <Row k="Question" v={s.number} />}
        {pages && <Row k={C.pages} v={pages} />}
        {s.licence && <Row k={C.licence} v={s.licence} />}
      </dl>
      {s.kind === "derived" && (
        <p className="flex gap-2 rounded-lg bg-muted p-3 text-sm">
          <SparklesIcon className="mt-0.5 size-4 shrink-0 text-muted-foreground" aria-hidden />
          {C.derivedNote}
        </p>
      )}
      {s.from.length > 0 && (
        <div className="flex flex-col gap-1">
          <p className="text-xs font-medium text-muted-foreground">{C.madeFrom}</p>
          <ul className="flex flex-col gap-1 text-sm">
            {s.from.map((f, i) => (
              <li key={i}>{f.label}</li>
            ))}
          </ul>
        </div>
      )}
      {s.url && (
        <a
          href={s.url}
          target="_blank"
          rel="noreferrer noopener"
          className="inline-flex items-center gap-1.5 text-sm underline underline-offset-4"
        >
          {C.open}
          <ExternalLinkIcon className="size-3.5" aria-label={C.opensNewTab} />
        </a>
      )}
    </div>
  )
}

export function SourceChip({ source, prefix, className }: { source: Source; prefix?: string; className?: string }) {
  const text = chipText(source, prefix)
  const Icon = source.kind === "derived" ? SparklesIcon : source.kind === "note" || source.kind === "resource" ? BookOpenIcon : FileTextIcon
  return (
    <Dialog>
      <DialogTrigger
        className={cn(
          "inline-flex min-h-8 max-w-full items-center gap-1.5 rounded-full border bg-background px-2.5 py-1 text-left text-xs leading-snug transition-colors hover:bg-muted focus-visible:ring-3 focus-visible:ring-ring/50 focus-visible:outline-none",
          source.recorded ? "text-foreground" : "border-dashed text-muted-foreground",
          className
        )}
        aria-label={`${text}. Show details`}
      >
        <Icon className="size-3.5 shrink-0 text-muted-foreground" aria-hidden />
        <span className="min-w-0 [overflow-wrap:anywhere]">{text}</span>
      </DialogTrigger>
      <DialogContent>
        <DialogHeader>
          <DialogTitle>{C.detailsTitle}</DialogTitle>
          <DialogDescription>{source.recorded ? source.label : C.notRecorded}</DialogDescription>
        </DialogHeader>
        <Details s={source} />
        <DialogFooter>
          <DialogClose render={<Button variant="outline" />}>{C.close}</DialogClose>
        </DialogFooter>
      </DialogContent>
    </Dialog>
  )
}

/** The same details, opened by code (Part 9 `open_source`): no chip, the dialog only. */
export function SourceDialog({ source, onClose }: { source: Source | null; onClose: () => void }) {
  return (
    <Dialog open={!!source} onOpenChange={(o) => !o && onClose()}>
      <DialogContent>
        <DialogHeader>
          <DialogTitle>{C.detailsTitle}</DialogTitle>
          <DialogDescription>{source?.recorded ? source.label : C.notRecorded}</DialogDescription>
        </DialogHeader>
        {source && <Details s={source} />}
        <DialogFooter>
          <DialogClose render={<Button variant="outline" />}>{C.close}</DialogClose>
        </DialogFooter>
      </DialogContent>
    </Dialog>
  )
}

/** One chip per source, wrapping. Nothing renders when the list is missing or empty. */
export function SourceChips({ sources, prefix, className, max }: { sources?: Source[] | null; prefix?: string; className?: string; max?: number }) {
  if (!sources?.length) return null
  const shown = max ? sources.slice(0, max) : sources
  return (
    <div className={cn("flex flex-wrap gap-1.5", className)}>
      {shown.map((s, i) => (
        <SourceChip key={`${s.kind}-${s.label}-${i}`} source={s} prefix={prefix} />
      ))}
    </div>
  )
}
