"use client"

import * as React from "react"
import Link from "next/link"
import { ExternalLinkIcon, PlayIcon, Undo2Icon } from "lucide-react"
import { toast } from "sonner"

import { Button } from "@/components/ui/button"
import { Field, FieldContent, FieldDescription, FieldLabel, FieldTitle } from "@/components/ui/field"
import { RadioGroup, RadioGroupItem } from "@/components/ui/radio-group"
import { Spinner } from "@/components/ui/spinner"
import { ToggleGroup, ToggleGroupItem } from "@/components/ui/toggle-group"
import { Section } from "@/components/admin/a-shared"
import type { LivePattern, LiveRun, LiveStatus, LiveUndo, LiveWeek } from "@/lib/admin-a"
import { ApiError, dayLabel, post } from "@/lib/api"
import { refreshAll, useApi } from "@/lib/use-api"

const PATTERNS: { id: LivePattern; line: string }[] = [
  { id: "strong", line: "Most work done, and mostly right." },
  { id: "mixed", line: "Some skipped, about half right." },
  { id: "weak", line: "Many tasks skipped, and many wrong." },
  { id: "varied", line: "A mix, week to week." },
  { id: "slipping", line: "Starts strong, then tails off." },
  { id: "recovering", line: "Starts weak, then picks up." },
]
const WEEKS = ["1", "2", "3", "4", "5", "6", "7", "8"]

const QUALITY: Record<string, string> = {
  strong: "var(--proof-proven)",
  mixed: "var(--proof-claimed)",
  weak: "var(--proof-review)",
}

/** A small count chip: a coloured dot, the number and its word, so the colour is never the only signal. */
function Count({ n, word, color }: { n: number; word: string; color: string }) {
  return (
    <span className="inline-flex items-center gap-1 rounded-md border px-1.5 py-0.5 text-xs">
      <span aria-hidden className="size-2 rounded-full" style={{ background: color }} />
      <span className="num font-medium">{n}</span>
      <span className="text-muted-foreground">{word}</span>
    </span>
  )
}

function WeekRow({ w }: { w: LiveWeek }) {
  const b = w.summary.blocks
  const i = w.summary.items
  return (
    <li className="flex flex-col gap-2 rounded-lg border p-3">
      <div className="flex flex-wrap items-center gap-2">
        <span className="font-medium tabular-nums">Week {w.week}</span>
        <span
          className="inline-flex items-center gap-1.5 rounded-full border px-2 py-0.5 text-xs font-medium capitalize"
          style={{ borderColor: QUALITY[w.quality] ?? "var(--border)" }}
        >
          <span aria-hidden className="size-2 rounded-full" style={{ background: QUALITY[w.quality] ?? "var(--muted-foreground)" }} />
          {w.quality} week
        </span>
        <span className="ml-auto text-xs text-muted-foreground tabular-nums">
          plan v{w.version_from} → v{w.version_to}
          {w.version_to === w.version_from && " (no change)"}
        </span>
      </div>
      <div className="flex flex-wrap items-center gap-1.5">
        <span className="w-12 text-xs text-muted-foreground">Topics</span>
        <Count n={b.done ?? 0} word="done" color="var(--proof-proven)" />
        <Count n={b.partial ?? 0} word="partial" color="var(--proof-claimed)" />
        <Count n={b.failed ?? 0} word="failed" color="var(--proof-practising)" />
        <Count n={b.missed ?? 0} word="missed" color="var(--proof-not-started)" />
      </div>
      <div className="flex flex-wrap items-center gap-1.5">
        <span className="w-12 text-xs text-muted-foreground">Tasks</span>
        <Count n={i.done ?? 0} word="done" color="var(--proof-proven)" />
        <Count n={i.failed ?? 0} word="failed" color="var(--proof-practising)" />
        <Count n={i.missed ?? 0} word="missed" color="var(--proof-not-started)" />
      </div>
      {w.summary.why.length > 0 ? (
        <ul className="ml-4 list-disc text-sm text-muted-foreground">
          {w.summary.why.map((s, k) => (
            <li key={k}>{s}</li>
          ))}
        </ul>
      ) : (
        <p className="text-xs text-muted-foreground">No rule fired this week.</p>
      )}
    </li>
  )
}

/** Live journey: writes simulated weeks onto the REAL student. The student app shows the result; Undo takes back the last run. */
export function LiveJourney({ sid }: { sid: string }) {
  const status = useApi<LiveStatus>(`admin/live/${sid}`)
  const [weeks, setWeeks] = React.useState("4")
  const [pattern, setPattern] = React.useState<LivePattern>("varied")
  const [busy, setBusy] = React.useState<"run" | "undo" | null>(null)
  const [out, setOut] = React.useState<LiveRun | null>(null)
  const [err, setErr] = React.useState<string | null>(null)
  const runs = status.data?.batches.length ?? 0

  async function run() {
    setBusy("run")
    setErr(null)
    toast(`Living ${weeks} week${weeks === "1" ? "" : "s"} on ${sid}…`)
    try {
      const r = await post<LiveRun>(`admin/live/${sid}`, { weeks: Number(weeks), pattern })
      setOut(r)
      toast.success(`Done. ${sid} is now on ${dayLabel(r.day).toLowerCase()}, plan version ${r.version}.`)
      refreshAll()
    } catch (e) {
      setErr((e as Error).message)
    } finally {
      setBusy(null)
    }
  }

  async function undo() {
    setBusy("undo")
    setErr(null)
    try {
      const r = await post<LiveUndo>(`admin/live/${sid}/undo`)
      setOut(null)
      toast.success(`Last run taken back. ${sid} is on ${dayLabel(r.day).toLowerCase()}, plan version ${r.version}.`)
      refreshAll()
    } catch (e) {
      const msg =
        e instanceof ApiError && e.status === 404
          ? "Nothing to undo: no live run on this student."
          : e instanceof ApiError && e.status === 409
            ? e.message
            : (e as Error).message
      setErr(msg)
      if (e instanceof ApiError && e.status === 409) toast.error(msg)
    } finally {
      setBusy(null)
    }
  }

  return (
    <Section
      id="live-journey"
      title="Live journey: changes the real student record"
      hint="Writes simulated weeks to this student's real record. Their plan, clock, answers and past weeks change in the student app. Undo takes back the last run only if the student has not answered since."
      className="border-primary/40"
    >
      <div className="flex flex-col gap-1.5">
        <p id="live-weeks" className="text-sm font-medium">
          Weeks
        </p>
        <ToggleGroup
          aria-labelledby="live-weeks"
          variant="outline"
          size="sm"
          value={[weeks]}
          onValueChange={(v) => v[0] && setWeeks(v[0])}
          disabled={!!busy}
        >
          {WEEKS.map((n) => (
            <ToggleGroupItem key={n} value={n} className="num min-w-9">
              {n}
            </ToggleGroupItem>
          ))}
        </ToggleGroup>
      </div>
      <div className="flex flex-col gap-1.5">
        <p id="live-pattern" className="text-sm font-medium">
          How the weeks go
        </p>
        <RadioGroup
          aria-labelledby="live-pattern"
          value={pattern}
          onValueChange={(v) => setPattern(v as LivePattern)}
          disabled={!!busy}
          className="grid gap-2 sm:grid-cols-2 lg:grid-cols-3"
        >
          {PATTERNS.map((p) => (
            <FieldLabel key={p.id} htmlFor={`live-${p.id}`}>
              <Field orientation="horizontal">
                <RadioGroupItem value={p.id} id={`live-${p.id}`} />
                <FieldContent>
                  <FieldTitle className="capitalize">{p.id}</FieldTitle>
                  <FieldDescription>{p.line}</FieldDescription>
                </FieldContent>
              </Field>
            </FieldLabel>
          ))}
        </RadioGroup>
      </div>
      <div className="flex flex-wrap items-center gap-2">
        <Button onClick={run} disabled={!!busy}>
          {busy === "run" ? <Spinner data-icon="inline-start" /> : <PlayIcon data-icon="inline-start" />}
          {busy === "run" ? `Living ${weeks} week${weeks === "1" ? "" : "s"}…` : `Run ${weeks} week${weeks === "1" ? "" : "s"}`}
        </Button>
        <Button variant="outline" onClick={undo} disabled={!!busy || runs === 0}>
          {busy === "undo" ? <Spinner data-icon="inline-start" /> : <Undo2Icon data-icon="inline-start" />}
          Undo last run
        </Button>
        <Button nativeButton={false} variant="ghost" render={<Link href={`/s/${sid}`} target="_blank" rel="noopener" />}>
          <ExternalLinkIcon data-icon="inline-start" />
          Open the student&apos;s view
        </Button>
        <span className="text-xs text-muted-foreground tabular-nums">
          {runs === 0 ? "No live runs yet." : `${runs} live run${runs === 1 ? "" : "s"} on this student.`}
        </span>
      </div>
      {busy === "run" && (
        <p role="status" className="text-xs text-muted-foreground">
          Answering each week&apos;s tasks and re-planning after each one. This takes 5 to 30 seconds.
        </p>
      )}
      {err && (
        <p role="alert" className="text-sm text-destructive">
          {err}
        </p>
      )}
      {out && (
        <div className="flex flex-col gap-2" role="status">
          {out.line && <p className="text-sm font-medium">{out.line}</p>}
          <ol className="flex flex-col gap-2">
            {out.weeks.map((w) => (
              <WeekRow key={w.week} w={w} />
            ))}
          </ol>
        </div>
      )}
    </Section>
  )
}
