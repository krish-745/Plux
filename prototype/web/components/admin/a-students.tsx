"use client"

import * as React from "react"
import Link from "next/link"

import { Input } from "@/components/ui/input"
import { ErrorState, Loading } from "@/components/funda/states"
import { ColumnChart, LineChart, SegmentBar, fmt } from "@/components/admin/charts"
import { Empty, PageHead, Section, TableBox, th, td } from "@/components/admin/a-shared"
import type { DayValue, Patterns } from "@/lib/admin-a"
import { pctOf } from "@/lib/admin-a"
import { useApi } from "@/lib/use-api"

export const dayPoints = (xs: DayValue[]) => xs.map((x) => ({ day: x.day, value: x.value }))
export const hourBins = (hours: { hour: number; value: number }[]) =>
  Array.from({ length: 24 }, (_, h) => ({ label: String(h), value: hours.find((x) => x.hour === h)?.value ?? 0 }))

/** At most five segments: the four largest patterns, then "Other" for the rest. Empty patterns get no colour. */
function patternParts(labels: { label: string; count: number }[]) {
  const live = labels.filter((l) => l.count > 0).sort((a, b) => b.count - a.count)
  if (live.length <= 5) return live.map((l) => ({ label: l.label, count: l.count }))
  const rest = live.slice(4)
  return [...live.slice(0, 4).map((l) => ({ label: l.label, count: l.count })), { label: `Other (${rest.map((l) => l.label).join(", ")})`, count: rest.reduce((a, l) => a + l.count, 0) }]
}

export function StudentsView() {
  const { data, error, reload } = useApi<Patterns>("admin/patterns")
  const [q, setQ] = React.useState("")
  const [pattern, setPattern] = React.useState("all")
  const [tag, setTag] = React.useState("all")
  if (error) return <ErrorState error={error} onRetry={reload} />
  if (!data) return <Loading step="Reading every student's behaviour…" />
  const tags = Array.from(new Set(data.rows.map((r) => r.tag)))
  const rows = data.rows.filter(
    (r) =>
      (pattern === "all" || r.pattern === pattern) &&
      (tag === "all" || r.tag === tag) &&
      (!q || (r.student + " " + r.label).toLowerCase().includes(q.toLowerCase()))
  )
  const sel = "h-8 rounded-lg border border-input bg-transparent px-2 text-sm"
  return (
    <>
      <PageHead title="Students" line={data.line} tag={data.tag} count={data.rows.length} />
      <Section title="How students study" hint="Each student gets one label, from a rule you can read on their page.">
        {/* only labels with students get a colour: five hues, never cycled (dataviz rule) */}
        <SegmentBar parts={patternParts(data.labels)} />
        {data.labels.some((l) => l.count === 0) && (
          <p className="text-xs text-muted-foreground">
            No one yet: {data.labels.filter((l) => l.count === 0).map((l) => l.label).join(", ")}.
          </p>
        )}
      </Section>
      <div className="grid gap-4 lg:grid-cols-2">
        <Section title="Accuracy by day">
          <LineChart series={[{ id: "acc", name: "Right", points: dayPoints(data.cohort.accuracy_by_day) }]} format={fmt.pct} yMin={0} yMax={1} />
        </Section>
        <Section title="Answers by day">
          <LineChart series={[{ id: "n", name: "Answers", points: dayPoints(data.cohort.answers_by_day) }]} format={fmt.int} />
        </Section>
      </div>
      <Section title="Answers by hour of day">
        {data.cohort.hours.length ? <ColumnChart bins={hourBins(data.cohort.hours)} labelEvery={3} /> : <Empty>No answers have a time on them yet.</Empty>}
      </Section>
      <Section title="Every student">
        <div className="flex flex-wrap gap-2">
          <Input aria-label="Search students" placeholder="Search by id or goal" className="max-w-56" value={q} onChange={(e) => setQ(e.target.value)} />
          <select aria-label="Filter by pattern" className={sel} value={pattern} onChange={(e) => setPattern(e.target.value)}>
            <option value="all">All patterns</option>
            {data.labels.map((l) => (
              <option key={l.label} value={l.label}>
                {l.label} ({l.count})
              </option>
            ))}
          </select>
          <select aria-label="Filter by kind of data" className={sel} value={tag} onChange={(e) => setTag(e.target.value)}>
            <option value="all">All kinds</option>
            {tags.map((t) => (
              <option key={t}>{t}</option>
            ))}
          </select>
          <span className="self-center text-xs text-muted-foreground tabular-nums">
            {rows.length} of {data.rows.length}
          </span>
        </div>
        {rows.length === 0 ? (
          <Empty>No student matches. Clear a filter.</Empty>
        ) : (
          <TableBox>
            <thead>
              <tr>
                {["Student", "Goal", "Kind", "Pattern", "Answers", "Days away", "Hint rate"].map((h) => (
                  <th key={h} className={th}>
                    {h}
                  </th>
                ))}
              </tr>
            </thead>
            <tbody>
              {rows.map((r) => (
                <tr key={r.student}>
                  <td className={td}>
                    <Link href={`/admin/students/${r.student}`} className="font-medium underline underline-offset-2">
                      {r.student}
                    </Link>
                  </td>
                  <td className={td + " max-w-72 min-w-48 text-xs text-muted-foreground"}>{r.label}</td>
                  <td className={td}>{r.tag}</td>
                  <td className={td} title={r.rule}>
                    {r.pattern}
                  </td>
                  <td className={td}>{r.answers}</td>
                  <td className={td}>{r.days_away === null ? <span className="text-muted-foreground">not recorded</span> : r.days_away}</td>
                  <td className={td}>
                    {r.hint_rate.value === null ? <span className="text-muted-foreground">not recorded</span> : `${pctOf(r.hint_rate.value)} of ${r.hint_rate.count}`}
                  </td>
                </tr>
              ))}
            </tbody>
          </TableBox>
        )}
      </Section>
    </>
  )
}
