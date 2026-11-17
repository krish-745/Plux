"use client"

// The finished-scenario panel of the time machine: charts, review checks, what changed, per-student rows, the
// model-written summary, and the two-scenario comparison. Every number comes from the API with its count.

import * as React from "react"
import Link from "next/link"
import { Trash2Icon } from "lucide-react"
import { toast } from "sonner"

import { Button } from "@/components/ui/button"
import { Spinner } from "@/components/ui/spinner"
import { ErrorState, Loading } from "@/components/funda/states"
import { LineChart, StatTile, fmt, type Series } from "@/components/admin/charts"
import { Section, TableBox, TagPill, VerdictLabel, td, th, usePoll } from "@/components/admin/b-common"
import { del, post } from "@/lib/api"
import { useApi } from "@/lib/use-api"
import type { Compare, Digest, NamedTopic, Scenario, ScenarioStudent, StudentDiff } from "@/lib/admin-b"

type Pts = Record<string, { day: number; value: number | null }[]>

/** One unit per chart, one y-axis. Minutes planned and done share minutes, so they share a chart. */
export function SeriesCharts({ s, who }: { s: Pts; who: string }) {
  const one = (id: string, name: string) => [{ id, name, points: s[id] ?? [] }] as Series[]
  return (
    <div className="grid gap-5 md:grid-cols-2">
      <LineChart title={`Proven topics (${who}, Simulated)`} series={one("proven_topics", "Proven topics")} format={fmt.one} />
      <LineChart title="Mean belief that a topic is known" series={one("mean_belief", "Mean belief")} format={fmt.pct} yMin={0} yMax={1} />
      <LineChart title="Accuracy of the day's answers" series={one("accuracy", "Accuracy")} format={fmt.pct} yMin={0} yMax={1} />
      <LineChart
        title="Minutes a day: planned and done"
        series={[
          { id: "minutes_planned", name: "Planned", points: s.minutes_planned ?? [] },
          { id: "minutes_done", name: "Done", points: s.minutes_done ?? [] },
        ]}
        format={fmt.min}
      />
      <LineChart title="Answers per day" series={one("answers", "Answers")} format={fmt.int} />
      <LineChart title="Reviews due" series={one("reviews_due", "Reviews due")} format={fmt.int} />
    </div>
  )
}

function Names({ items, none }: { items: NamedTopic[]; none: string }) {
  if (!items.length) return <span className="text-muted-foreground">{none}</span>
  return <>{items.map((t) => t.name).join(", ")}</>
}

function DiffPanel({ d }: { d: StudentDiff }) {
  return (
    <div className="flex flex-col gap-3 text-sm">
      <p className="tabular-nums">
        Proven topics {d.proven_before} to {d.proven_after}. Plan version {d.plan_version_before} to {d.plan_version_after}.
      </p>
      <dl className="grid gap-x-4 gap-y-2 md:grid-cols-[10rem_1fr]">
        <dt className="text-muted-foreground">Newly proven ({d.newly_proven.length})</dt>
        <dd><Names items={d.newly_proven} none="None" /></dd>
        <dt className="text-muted-foreground">Added to the week ({d.added_to_week.length})</dt>
        <dd><Names items={d.added_to_week} none="None" /></dd>
        <dt className="text-muted-foreground">Removed from the week ({d.removed_from_week.length})</dt>
        <dd><Names items={d.removed_from_week} none="None" /></dd>
      </dl>
      <div>
        <p className="mb-1 font-medium">Plan changes ({d.plan_changes.length})</p>
        {d.plan_changes.length === 0 ? (
          <p className="text-muted-foreground">The plan did not change.</p>
        ) : (
          <ol className="flex flex-col gap-1.5">
            {d.plan_changes.map((c) => (
              <li key={c.version} className="rounded-md border p-2">
                <span className="tabular-nums text-xs text-muted-foreground">
                  Version {c.version}{c.day != null ? `, day ${c.day}` : ""}
                </span>
                <p>{c.why}</p>
                {!c.has_reason && <p className="text-xs font-medium text-destructive">No reason was recorded for this change.</p>}
              </li>
            ))}
          </ol>
        )}
      </div>
    </div>
  )
}

function NextStep({ d, onRun }: { d: Digest; onRun: () => void }) {
  const label = d.allowed.find((a) => a.id === d.next_step)?.label ?? d.next_step
  if (d.next_step === "nothing") return <p className="text-sm text-muted-foreground">Next step: {label}.</p>
  if (d.next_step === "run_scenario")
    return <Button size="sm" variant="outline" onClick={onRun}>{label}</Button>
  if (d.next_step === "run_twins")
    return <Button size="sm" variant="outline" nativeButton={false} render={<Link href="/admin/twins" />}>{label}</Button>
  if (d.next_step === "open_journey" || d.next_step === "fast_forward")
    return <Button size="sm" variant="outline" nativeButton={false} render={<Link href="/admin/students" />}>{label}</Button>
  return <p className="text-sm text-muted-foreground">Next step: {label}. That page is not part of this view.</p>
}

function DigestBox({ id, onRun }: { id: string; onRun: () => void }) {
  const { data, error, reload } = useApi<Digest>(`admin/digest/scenario/${id}`)
  if (error) return <ErrorState error={error} onRetry={reload} />
  if (!data) return <Loading step="Writing the summary…" rows={1} />
  return (
    <div className="flex flex-col gap-2 rounded-lg border bg-muted/40 p-3">
      <p className="font-medium text-pretty">{data.headline}</p>
      <ul className="list-disc pl-5 text-sm">
        {data.points.map((p, i) => <li key={i}>{p}</li>)}
      </ul>
      <p className="text-sm text-muted-foreground">{data.why}</p>
      <div className="flex flex-wrap items-center gap-3">
        <NextStep d={data} onRun={onRun} />
        <span className="text-xs text-muted-foreground">{data.label}</span>
      </div>
    </div>
  )
}

export function ScenarioPanel({ id, onDeleted, onRun }: { id: string; onDeleted: () => void; onRun: () => void }) {
  const { data: sc, error, reload } = useApi<Scenario>(`admin/time/scenarios/${id}`)
  const [open, setOpen] = React.useState<string | null>(null)
  const [deleting, setDeleting] = React.useState(false)
  usePoll(sc?.state === "running" || sc?.state === "queued", reload)

  async function remove() {
    setDeleting(true)
    try {
      await del(`admin/time/scenarios/${id}`)
      toast.success("Deleted. It was a throwaway copy; no real student changed.")
      onDeleted()
    } catch (e) {
      toast.error((e as Error).message)
    } finally {
      setDeleting(false)
    }
  }

  if (error) return <ErrorState error={error} onRetry={reload} />
  if (!sc) return <Loading step="Opening the scenario…" />
  const head = (
    <div className="flex flex-wrap items-start justify-between gap-3">
      <div className="min-w-0">
        <h2 className="font-heading text-lg">Scenario {sc.id}</h2>
        <p className="text-sm text-pretty"><TagPill tag={sc.tag} /> <span className="ml-1">{sc.line}</span></p>
      </div>
      <Button variant="outline" size="sm" onClick={remove} disabled={deleting}>
        {deleting ? <Spinner data-icon="inline-start" /> : <Trash2Icon data-icon="inline-start" />}
        Delete this copy
      </Button>
    </div>
  )
  if (sc.state !== "done" || !sc.cohort) {
    return (
      <section className="flex flex-col gap-3 rounded-xl border bg-card p-4">
        {head}
        {(sc.state === "running" || sc.state === "queued") && (
          <div role="progressbar" aria-valuenow={Math.round(sc.progress * 100)} aria-valuemin={0} aria-valuemax={100} aria-label="Scenario progress" className="h-2 overflow-hidden rounded-full bg-muted">
            <div className="h-full bg-foreground transition-[width]" style={{ width: `${Math.round(sc.progress * 100)}%` }} />
          </div>
        )}
        {sc.error && <p className="text-sm text-destructive">{sc.error}</p>}
        <p className="text-sm text-muted-foreground">{sc.empty}</p>
      </section>
    )
  }
  const co = sc.cohort
  const students = sc.per_student ?? []
  const picked = students.find((s) => s.student === open)
  const reasons = new Map<string, number>()
  students.forEach((s) => s.diff?.plan_changes.forEach((c) => reasons.set(c.why, (reasons.get(c.why) ?? 0) + 1)))
  const n = sc.students.count
  return (
    <section className="flex flex-col gap-6 rounded-xl border bg-card p-4">
      {head}
      <p className="text-xs text-muted-foreground">
        Everything here ran on copies of {n} student{n === 1 ? "" : "s"} (Simulated). The students themselves are not changed.
      </p>
      <DigestBox id={sc.id} onRun={onRun} />

      <div className="flex flex-col gap-3">
        <h3 className="font-heading text-base">Cohort over {sc.days} days</h3>
        <SeriesCharts s={co.series} who={`${n} students`} />
      </div>

      <div className="flex flex-col gap-3">
        <h3 className="font-heading text-base">Review checks</h3>
        <ul className="flex flex-col divide-y rounded-lg border">
          {co.checks.map((c) => (
            <li key={c.id} className="flex flex-col gap-1 p-3">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <span className="font-medium">{c.label}</span>
                <VerdictLabel v={c.passed ? "pass" : "fail"} />
              </div>
              <p className="text-sm tabular-nums">{c.count} of {c.of} {c.unit}, across {c.of_students} students{!c.passed ? ` (${c.students_with} affected)` : ""}.</p>
              <p className="text-xs text-muted-foreground">{c.tip}</p>
            </li>
          ))}
        </ul>
      </div>

      <div className="flex flex-col gap-3">
        <h3 className="font-heading text-base">What changed</h3>
        <div className="grid grid-cols-2 gap-3 md:grid-cols-4">
          <StatTile label="Proven topics" value={`${co.diff.proven_before} to ${co.diff.proven_after}`} sub={`${co.diff.newly_proven} newly proven, ${n} students`} tag="Simulated" />
          <StatTile label="Added to a week" value={fmt.int(co.diff.added_to_week)} sub={`topics, ${n} students`} tag="Simulated" />
          <StatTile label="Removed from a week" value={fmt.int(co.diff.removed_from_week)} sub={`topics, ${n} students`} tag="Simulated" />
          <StatTile label="Plan changes" value={fmt.int(co.diff.plan_changes)} sub={`${co.answers} answers`} tag="Simulated" />
        </div>
        {reasons.size > 0 && (
          <div>
            <p className="mb-1 text-sm font-medium">Why the plans changed</p>
            <ul className="flex flex-col gap-1 text-sm">
              {[...reasons.entries()].sort((a, b) => b[1] - a[1]).map(([why, k]) => (
                <li key={why} className="flex gap-2"><span className="w-8 shrink-0 text-right tabular-nums">{k}</span><span>{why}</span></li>
              ))}
            </ul>
          </div>
        )}
      </div>

      <div className="flex flex-col gap-3">
        <h3 className="font-heading text-base">Each student</h3>
        <TableBox label="Students in this scenario">
          <thead>
            <tr>{["Student", "Persona", "Answers", "Accuracy", "Proven", "Plan changes", "Checks failed", ""].map((h) => <th key={h} className={th}>{h}</th>)}</tr>
          </thead>
          <tbody>
            {students.map((s) => <StudentRow key={s.student} s={s} open={open === s.student} toggle={() => setOpen(open === s.student ? null : s.student)} />)}
          </tbody>
        </TableBox>
        {picked && picked.series && picked.diff && (
          <div className="flex flex-col gap-4 rounded-lg border p-3" aria-live="polite">
            <h4 className="font-heading text-base">{picked.student}: {picked.persona_name}</h4>
            <SeriesCharts s={picked.series} who={`${picked.student}, 1 student`} />
            <DiffPanel d={picked.diff} />
          </div>
        )}
      </div>
    </section>
  )
}

function StudentRow({ s, open, toggle }: { s: ScenarioStudent; open: boolean; toggle: () => void }) {
  const failed = Object.values(s.checks).filter((c) => c.count > 0).length
  return (
    <tr className={open ? "bg-muted/50" : ""}>
      <td className={`${td} font-medium`}>{s.student}</td>
      <td className={td}>{s.persona_name}</td>
      <td className={td}>{s.answers}</td>
      <td className={td}>{s.accuracy === null ? "no answers" : fmt.pct(s.accuracy)}</td>
      <td className={td}>{s.diff ? `${s.diff.proven_before} to ${s.diff.proven_after}` : "none"}</td>
      <td className={td}>{s.diff?.plan_changes.length ?? 0}</td>
      <td className={td}>{failed} of {Object.keys(s.checks).length}</td>
      <td className={td}>
        <Button size="sm" variant="ghost" onClick={toggle} aria-expanded={open}>{open ? "Close" : "Open"}</Button>
      </td>
    </tr>
  )
}

// ---------------------------------------------------------------- compare

const MEASURES: [string, string, (v: number) => string, number?, number?][] = [
  ["proven_topics", "Proven topics", fmt.one],
  ["mean_belief", "Mean belief", fmt.pct, 0, 1],
  ["accuracy", "Accuracy", fmt.pct, 0, 1],
  ["answers", "Answers per day", fmt.int],
]
const ROW_LABELS: Record<string, string> = {
  proven: "Proven topics", newly_proven: "Newly proven", plan_changes: "Plan changes", answers: "Answers", accuracy: "Accuracy",
  days_studied: "Days studied", false_proven: "Wrongly proven", wheel_spin: "Stuck topics", belief: "Mean belief",
}
const fmtEnd = (k: string, v: number | null) => (v === null ? "none" : k === "accuracy" || k === "belief" ? fmt.pct(v) : String(v))

export function ComparePanel({ a, b, onClose }: { a: string; b: string; onClose: () => void }) {
  const [res, setRes] = React.useState<{ key: string; data?: Compare; error?: Error } | null>(null)
  const key = `${a}|${b}`
  React.useEffect(() => {
    let live = true
    post<Compare>("admin/time/compare", { a, b })
      .then((data) => live && setRes({ key, data }))
      .catch((error: Error) => live && setRes({ key, error }))
    return () => { live = false }
  }, [a, b, key])
  const r = res?.key === key ? res : null
  return (
    <Section title={`Compare ${a} with ${b}`} hint="Same students, two runs. Simulated, on copies.">
      <div><Button size="sm" variant="ghost" onClick={onClose}>Close the comparison</Button></div>
      {!r ? <Loading step="Comparing the two runs…" /> : r.error ? <ErrorState error={r.error} /> : r.data && <CompareBody c={r.data} />}
    </Section>
  )
}

function CompareBody({ c }: { c: Compare }) {
  const nameA = `A: ${c.a.id}`
  const nameB = `B: ${c.b.id}`
  return (
    <div className="flex flex-col gap-5">
      <p className="text-sm text-pretty"><TagPill tag={c.tag} /> <span className="ml-1">{c.line}</span></p>
      <p className="text-xs text-muted-foreground tabular-nums">
        A: {c.a.persona}, {c.a.days} days, seed {c.a.seed}. B: {c.b.persona}, {c.b.days} days, seed {c.b.seed}. {c.students.count} students in common.
      </p>
      <div className="grid gap-5 md:grid-cols-2">
        {MEASURES.map(([k, name, f, lo, hi]) => (
          <LineChart key={k} title={`${name}, cohort`} format={f} yMin={lo} yMax={hi}
            series={[{ id: `a-${k}`, name: nameA, points: c.series.a[k] ?? [] }, { id: `b-${k}`, name: nameB, points: c.series.b[k] ?? [] }]} />
        ))}
      </div>
      <TableBox label="Students, A against B">
        <thead>
          <tr><th className={th}>Student</th><th className={th}>Measure</th><th className={th}>A</th><th className={th}>B</th><th className={th}>Difference</th></tr>
        </thead>
        <tbody>
          {c.rows.flatMap((r) =>
            Object.keys(ROW_LABELS).map((k, i) => {
              const d = r.difference[k]
              const differs = r.differs.includes(k)
              return (
                <tr key={`${r.student}-${k}`} className={differs ? "bg-muted/60" : ""}>
                  <td className={`${td} font-medium`}>{i === 0 ? r.student : ""}</td>
                  <td className={td}>{ROW_LABELS[k]}</td>
                  <td className={td}>{fmtEnd(k, (r.a as unknown as Record<string, number | null>)[k])}</td>
                  <td className={td}>{fmtEnd(k, (r.b as unknown as Record<string, number | null>)[k])}</td>
                  <td className={`${td} whitespace-nowrap`}>
                    {differs ? <strong>Differs by {d != null && d > 0 ? "+" : ""}{d != null ? (k === "accuracy" || k === "belief" ? `${Math.round(d * 1000) / 10}%` : d) : ""}</strong> : <span className="text-muted-foreground">Same</span>}
                  </td>
                </tr>
              )
            })
          )}
        </tbody>
      </TableBox>
      <div>
        <p className="mb-1 text-sm font-medium">Review checks (count of problems)</p>
        <TableBox label="Checks, A against B">
          <thead><tr><th className={th}>Check</th><th className={th}>A</th><th className={th}>B</th><th className={th}>Result</th></tr></thead>
          <tbody>
            {c.checks.map((k) => (
              <tr key={k.id} className={k.differs ? "bg-muted/60" : ""}>
                <td className={td}>{k.label}</td><td className={td}>{k.a}</td><td className={td}>{k.b}</td>
                <td className={td}>{k.differs ? <strong>Differs</strong> : <span className="text-muted-foreground">Same</span>}</td>
              </tr>
            ))}
          </tbody>
        </TableBox>
      </div>
    </div>
  )
}
