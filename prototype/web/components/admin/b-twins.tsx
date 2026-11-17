"use client"

import * as React from "react"
import { toast } from "sonner"

import { Button } from "@/components/ui/button"
import { Spinner } from "@/components/ui/spinner"
import { ErrorState, Loading } from "@/components/funda/states"
import { PageHead, Section, TagPill } from "@/components/admin/b-common"
import { post } from "@/lib/api"
import { useApi } from "@/lib/use-api"
import type { AdminStudents, TwinSide, Twins } from "@/lib/admin-b"

function Plan({ side, only, onlyWord }: { side: TwinSide; only: Set<string>; onlyWord: string }) {
  const strong = side.quality === "strong"
  return (
    <div className="flex min-w-0 flex-col gap-3 rounded-lg border p-3">
      <div>
        <h3 className="font-heading text-base">{strong ? "Strong copy" : "Weak copy"}</h3>
        <p className="text-xs text-muted-foreground tabular-nums">
          Got {Math.round(side.right_share * 100)}% right across {side.answered} answers. Plan version {side.version_from} to{" "}
          {side.version_to}. Simulated, on a copy.
        </p>
      </div>
      {side.week.length ? (
        <ol className="flex flex-col gap-2">
          {side.week.map((b) => {
            const mine = only.has(b.topic)
            return (
              <li key={b.topic} className={`rounded-md border p-2 text-sm ${mine ? "border-foreground/40 bg-muted/60" : ""}`}>
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <span className="min-w-0 font-medium">{b.name}</span>
                  <span className="tabular-nums text-xs text-muted-foreground">{b.minutes} min</span>
                </div>
                {b.why && <p className="text-xs text-muted-foreground">{b.why}</p>}
                {mine && <p className="mt-1 text-xs font-medium">{onlyWord}</p>}
              </li>
            )
          })}
        </ol>
      ) : (
        <p className="text-sm text-muted-foreground">No topics in this copy&apos;s week.</p>
      )}
      <div className="rounded-md bg-muted p-2 text-sm">
        <p className="mb-1 text-xs font-medium text-muted-foreground">The change card for this copy</p>
        {side.change?.text ? <p>{side.change.text}</p> : <p className="text-muted-foreground">The plan did not change.</p>}
      </div>
    </div>
  )
}

export default function TwinsView() {
  const students = useApi<AdminStudents>("admin/students")
  const [sid, setSid] = React.useState<string | null>(null)
  const [res, setRes] = React.useState<Twins | null>(null)
  const [busy, setBusy] = React.useState(false)
  const [err, setErr] = React.useState<Error | null>(null)
  const chosen = sid ?? students.data?.default ?? ""

  async function run() {
    setBusy(true)
    setErr(null)
    toast.info("Running two copies. This takes a few seconds.")
    try {
      setRes(await post<Twins>(`admin/twins?student=${encodeURIComponent(chosen)}`))
    } catch (e) {
      setErr(e as Error)
      toast.error((e as Error).message)
    } finally {
      setBusy(false)
    }
  }

  return (
    <div className="flex flex-col gap-6">
      <PageHead href="/admin/twins" line={res?.line} tag={res?.tag} />
      <Section title="Pick a student" hint="Two copies of the student take a week of quizzes, one answering 90% right and one 25%. The student is not changed.">
        {students.error ? (
          <ErrorState error={students.error} onRetry={students.reload} />
        ) : !students.data ? (
          <Loading step="Reading the student list…" rows={1} />
        ) : (
          <div className="flex flex-wrap items-end gap-3">
            <div className="flex flex-col gap-1">
              <label htmlFor="tw-student" className="text-sm font-medium">Student</label>
              <select
                id="tw-student"
                value={chosen}
                onChange={(e) => setSid(e.target.value)}
                className="h-9 min-w-48 rounded-lg border border-input bg-transparent px-2 text-sm"
              >
                {students.data.students.map((s) => (
                  <option key={s.id} value={s.id}>
                    {s.label || s.id} ({s.tag})
                  </option>
                ))}
              </select>
            </div>
            <Button onClick={run} disabled={busy || !chosen}>
              {busy && <Spinner data-icon="inline-start" />}
              {busy ? "Running…" : "Compare strong and weak"}
            </Button>
          </div>
        )}
        {err && <ErrorState error={err} onRetry={run} />}
        {busy && <Loading step="Running the strong copy, then the weak copy…" rows={1} />}
      </Section>

      {res && (
        <Section title={`${res.label || res.student}, two copies`}>
          <p className="flex flex-wrap items-center gap-2 text-xs text-muted-foreground">
            <TagPill tag={res.tag} /> <span className="tabular-nums">1 student, {res.students.copies} copies</span>
          </p>
          <p
            className={`rounded-md p-2 text-sm ${res.different ? "bg-muted" : "border border-destructive text-destructive"}`}
            role="status"
          >
            {res.different
              ? `Plans differ: ${res.diff.only_strong.length} topic${res.diff.only_strong.length === 1 ? "" : "s"} only in the strong plan, ${res.diff.only_weak.length} only in the weak plan, ${res.diff.same.length} in both.`
              : "Problem: the two plans came out the same, so the plan did not react."}
          </p>
          <div className="grid gap-3 md:grid-cols-2">
            <Plan side={res.strong} only={new Set(res.diff.only_strong.map((t) => t.topic))} onlyWord="Only in the strong plan" />
            <Plan side={res.weak} only={new Set(res.diff.only_weak.map((t) => t.topic))} onlyWord="Only in the weak plan" />
          </div>
        </Section>
      )}
      {!res && !busy && !err && students.data && (
        <p className="text-sm text-muted-foreground">Nothing run yet. Pick a student and compare their two copies.</p>
      )}
    </div>
  )
}
