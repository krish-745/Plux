"use client"

import * as React from "react"
import { DownloadIcon } from "lucide-react"

import { Button } from "@/components/ui/button"
import { Input } from "@/components/ui/input"
import { ErrorState, Loading } from "@/components/funda/states"
import { StatTile, seriesColor } from "@/components/admin/charts"
import {
  Empty,
  PageHead,
  Section,
  TableBox,
  th,
  td,
} from "@/components/admin/a-shared"
import type { Coverage, CoverageRow } from "@/lib/admin-a"
import { useApi } from "@/lib/use-api"

const BUCKETS = ["0", "1", "2", "3+"] as const
const BUCKET_LABEL: Record<(typeof BUCKETS)[number], string> = {
  "0": "no questions",
  "1": "1 question",
  "2": "2 questions",
  "3+": "3 or more",
}

/** One row's topics split by how many questions each has; the legend sits above the table. */
function Stack({ r }: { r: CoverageRow }) {
  const total = BUCKETS.reduce((a, b) => a + (r.topics_by_questions[b] ?? 0), 0)
  if (!total)
    return <span className="text-xs text-muted-foreground">no topics</span>
  return (
    <div
      className="flex h-3 w-full min-w-28 gap-0.5 overflow-hidden rounded-full"
      role="img"
      aria-label={BUCKETS.map(
        (b) => `${r.topics_by_questions[b] ?? 0} with ${BUCKET_LABEL[b]}`
      ).join(", ")}
    >
      {BUCKETS.map((b, i) => {
        const n = r.topics_by_questions[b] ?? 0
        return n ? (
          <span
            key={b}
            title={`${n} topics with ${BUCKET_LABEL[b]}`}
            style={{ flexGrow: n, background: seriesColor(i) }}
          />
        ) : null
      })}
    </div>
  )
}

export function CoverageView() {
  const { data, error, reload } = useApi<Coverage>("admin/coverage")
  const [q, setQ] = React.useState("")
  if (error) return <ErrorState error={error} onRetry={reload} />
  if (!data) return <Loading step="Counting questions per topic…" />
  const gaps = data.gaps.rows.filter(
    (g) =>
      !q ||
      `${g.goal_name} ${g.topic_name}`.toLowerCase().includes(q.toLowerCase())
  )
  const mechanical = data.mechanical_software
  return (
    <>
      <PageHead title="Question coverage" line={data.line} tag={data.tag} />
      <div className="grid grid-cols-1 gap-3 sm:grid-cols-3">
        <StatTile
          label="Topics on some goal"
          value={String(data.topics.count)}
        />
        <StatTile
          label="With no questions"
          value={String(data.topics.no_questions)}
          sub="a plan can't check these"
        />
        <StatTile
          label="With fewer than 3"
          value={String(data.topics.fewer_than_3)}
          sub="repeats come fast here"
        />
      </div>
      {mechanical && (
        <Section title={`${mechanical.programme} → ${mechanical.goal}`}>
          <p className="text-sm">
            {mechanical.ready_units} of {mechanical.priority_units} priority skills have at least three checked questions.
          </p>
          <details className="text-sm">
            <summary className="cursor-pointer">View skill coverage</summary>
            <TableBox>
              <thead>
                <tr>
                  <th className={th}>Skill</th>
                  <th className={th}>Where to practise</th>
                  <th className={th}>Questions</th>
                </tr>
              </thead>
              <tbody>
                {mechanical.skills.map((skill) => (
                  <tr key={skill.skill}>
                    <td className={td}>{skill.name}</td>
                    <td className={td}>{skill.path === "outside" ? "Outside check" : "Study plan"}</td>
                    <td className={td}>{skill.questions}</td>
                  </tr>
                ))}
              </tbody>
            </TableBox>
          </details>
        </Section>
      )}
      <Section
        title="By programme and goal"
        hint="Each bar splits a goal's topics by how many questions they have."
      >
        <ul
          className="flex flex-wrap gap-x-4 gap-y-1 text-xs text-muted-foreground"
          aria-label="Legend"
        >
          {BUCKETS.map((b, i) => (
            <li key={b} className="flex items-center gap-1.5">
              <span
                className="size-2.5 rounded-sm"
                style={{ background: seriesColor(i) }}
                aria-hidden
              />
              {BUCKET_LABEL[b]}
            </li>
          ))}
        </ul>
        {data.rows.length === 0 ? (
          <Empty>No goals with students yet.</Empty>
        ) : (
          <TableBox>
            <thead>
              <tr>
                <th className={th}>Programme</th>
                <th className={th}>Goal</th>
                <th className={th}>Students</th>
                <th className={th}>Plans made</th>
                <th className={th}>Topics</th>
                <th className={th + " min-w-36"}>Questions per topic</th>
              </tr>
            </thead>
            <tbody className="tabular-nums">
              {data.rows.map((r) => (
                <tr key={r.programme + r.goal}>
                  <td className={td}>{r.programme}</td>
                  <td className={td}>
                    {r.goal_name}
                    {!r.has_map && (
                      <span className="block text-xs text-muted-foreground">
                        no topic map yet
                      </span>
                    )}
                  </td>
                  <td className={td}>{r.students}</td>
                  <td className={td}>{r.plans_made}</td>
                  <td className={td}>{r.topics}</td>
                  <td className={td}>
                    <Stack r={r} />
                    {r.topics > 0 && (
                      <span className="text-xs text-muted-foreground">
                        {BUCKETS.map((b) => r.topics_by_questions[b] ?? 0).join(
                          " / "
                        )}
                      </span>
                    )}
                  </td>
                </tr>
              ))}
            </tbody>
          </TableBox>
        )}
      </Section>
      <Section
        title={`The gap list (${data.gaps.count})`}
        hint="Goal topics with fewer than 3 questions, most students first. This is what to write questions for next."
      >
        <div className="flex flex-wrap items-center gap-2">
          <Input
            aria-label="Search the gap list"
            placeholder="Search goal or topic"
            className="max-w-64"
            value={q}
            onChange={(e) => setQ(e.target.value)}
          />
          <Button
            variant="outline"
            render={<a href="/api/admin/coverage.csv" download />}
            nativeButton={false}
          >
            <DownloadIcon data-icon="inline-start" />
            Export the gap list
          </Button>
        </div>
        {gaps.length === 0 ? (
          <Empty>
            {data.gaps.count
              ? "Nothing matches that search."
              : "No gaps: every goal topic has 3 or more questions."}
          </Empty>
        ) : (
          <TableBox>
            <thead>
              <tr>
                <th className={th}>Goal</th>
                <th className={th}>Topic</th>
                <th className={th}>Questions</th>
                <th className={th}>Students on the goal</th>
              </tr>
            </thead>
            <tbody className="tabular-nums">
              {gaps.slice(0, 200).map((g) => (
                <tr key={g.goal + g.topic}>
                  <td className={td}>{g.goal_name}</td>
                  <td className={td}>{g.topic_name}</td>
                  <td className={td}>{g.questions}</td>
                  <td className={td}>{g.students_on_goal}</td>
                </tr>
              ))}
            </tbody>
          </TableBox>
        )}
        {gaps.length > 200 && (
          <p className="text-xs text-muted-foreground">
            Showing 200 of {gaps.length}; the export has them all.
          </p>
        )}
      </Section>
    </>
  )
}
