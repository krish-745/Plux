"use client"

import * as React from "react"
import { CheckIcon, Trash2Icon, XIcon } from "lucide-react"
import { toast } from "sonner"

import { Button } from "@/components/ui/button"
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card"
import { Empty, EmptyDescription, EmptyHeader, EmptyTitle } from "@/components/ui/empty"
import { Item, ItemActions, ItemContent, ItemDescription, ItemGroup, ItemTitle } from "@/components/ui/item"
import { ToggleGroup, ToggleGroupItem } from "@/components/ui/toggle-group"
import { Tooltip, TooltipContent, TooltipTrigger } from "@/components/ui/tooltip"
import { PROOF, ProofBadge } from "@/components/funda/proof"
import { ReadyNextGroup } from "@/components/funda/ready-next"
import { StatusGlyph, type GlyphState } from "@/components/funda/path-view"
import { COPY } from "@/lib/copy"
import { cn } from "@/lib/utils"
import { ErrorState, Loading } from "@/components/funda/states"
import { useDockContext, useStudent } from "@/components/funda/student-context"
import { dayLabel, del, pct, type Model, type ProofState, type TopicRow } from "@/lib/api"
import { refreshAll, useApi } from "@/lib/use-api"
import { Heatmap, StreakPoints } from "@/components/funda/progress-bits"
import { Milestones, milestones, proofLeft, proofShare } from "@/components/funda/celebrate"
import type { Points } from "@/lib/api"

const FILTERS = [
  { v: "goal", label: "For your goal" },
  { v: "all", label: "Everything" },
  { v: "proven", label: "Proven" },
  { v: "practising", label: "Practising" },
  { v: "you_said_so", label: "You said so" },
]

const GLYPH: Record<ProofState, GlyphState> = {
  not_started: "not_started",
  you_said_so: "claimed",
  practising: "practising",
  proven: "proven",
  review_due: "review",
}

/** A 4px meter with its number beside it. The label and number carry the meaning; colour repeats it. */
function Meter({
  label,
  value,
  of,
  text,
  tone = "bg-[var(--proof-proven)]",
  ghost,
}: {
  label: string
  value: number
  of: number
  text: string
  tone?: string
  ghost?: number
}) {
  const w = (v: number) => `${of > 0 ? Math.min(100, (v / of) * 100) : 100}%`
  return (
    <div className="grid grid-cols-[minmax(0,7.5rem)_minmax(0,1fr)_auto] items-center gap-2 text-xs">
      <span className="truncate text-muted-foreground">{label}</span>
      <span
        role="meter"
        aria-label={`${label}: ${text}`}
        aria-valuemin={0}
        aria-valuemax={of}
        aria-valuenow={Math.min(value, of)}
        className="relative h-1 overflow-hidden rounded-full bg-muted"
      >
        {ghost !== undefined && (
          <span aria-hidden className="absolute inset-y-0 left-0 bg-amber-500/30" style={{ width: w(ghost) }} />
        )}
        <span
          className={cn("absolute inset-y-0 left-0 transition-[width] duration-200 ease-out motion-reduce:transition-none", tone)}
          style={{ width: w(value) }}
        />
      </span>
      <span className="num text-right font-mono text-muted-foreground">{text}</span>
    </div>
  )
}

/** The three proof conditions: met ones collapse into one line of ticks; only unmet ones draw a bar. */
function ProofConditions({ p }: { p: TopicRow["progress"] }) {
  const ability = Math.round(p.ability * 100)
  const abilityNeeded = Math.round(p.ability_needed * 100)
  const conds = [
    { label: "Enough checks", value: p.checks, of: p.checks_needed, met: p.checks >= p.checks_needed },
    {
      label: "Different ones right",
      value: p.distinct_passes,
      of: p.passes_needed,
      met: p.distinct_passes >= p.passes_needed,
    },
    { label: "Steady answers", value: ability, of: abilityNeeded, met: p.ability >= p.ability_needed },
  ]
  const met = conds.filter((c) => c.met)
  const unmet = conds.filter((c) => !c.met)
  return (
    <>
      {met.length > 0 && (
        <ul className="flex flex-wrap items-center gap-x-2 gap-y-0.5 text-xs text-muted-foreground" aria-label="Conditions met">
          {met.map((c, i) => (
            <li key={c.label} className="inline-flex items-center gap-1">
              {i > 0 && (
                <span aria-hidden className="mr-1">
                  ·
                </span>
              )}
              <CheckIcon className="size-3 shrink-0 text-[var(--proof-proven)]" strokeWidth={2} aria-hidden />
              <span>
                {c.label} <span className="num font-mono">{c.value}</span>{" "}
                <span className="num">(needs {c.of})</span>
              </span>
            </li>
          ))}
        </ul>
      )}
      {unmet.map((c) => (
        <Meter
          key={c.label}
          label={c.label}
          value={c.value}
          of={c.of}
          text={`${c.value} of ${c.of} needed`}
          tone="bg-amber-500"
        />
      ))}
    </>
  )
}

function TopicRowView({ t }: { t: TopicRow }) {
  const p = t.progress
  const onRoad = t.state === "practising" || t.state === "review_due"
  const share = proofShare(p)
  return (
    <div className="flex flex-col gap-1.5 px-3 py-2">
      <div className="flex min-h-6 flex-wrap items-center gap-x-2 gap-y-1">
        <StatusGlyph state={GLYPH[t.state]} />
        <span className="min-w-0 flex-1 truncate text-sm font-medium">{t.name}</span>
        {t.for_goal && (
          <span className="rounded-[4px] border px-1.5 text-[11px] leading-5 text-muted-foreground">goal needs this</span>
        )}
        {t.strength && (
          <span className="rounded-[4px] bg-muted px-1.5 text-[11px] leading-5 text-muted-foreground">
            {t.state === "you_said_so" ? "not checked yet" : `${t.strength} evidence`}
          </span>
        )}
        <Tooltip>
          <TooltipTrigger render={<span className="cursor-help" />}>
            <ProofBadge state={t.state} className="[&_svg]:hidden" />
          </TooltipTrigger>
          <TooltipContent>{PROOF[t.state].hint}</TooltipContent>
        </Tooltip>
      </div>
      {t.claimed_level !== null && t.state === "you_said_so" && (
        <p className="pl-5.5 text-xs text-muted-foreground">
          You said{" "}
          {t.claimed_level >= 0.6 ? "you know it well" : t.claimed_level >= 0.4 ? "you know some" : "you're new to it"}.
        </p>
      )}
      {(t.bar || onRoad || t.state === "proven") && (
        <div className="flex flex-col gap-1 pl-5.5">
          {t.bar && (
            <Meter
              label={COPY.strength.label}
              value={Math.round(t.bar.value * 100)}
              of={100}
              text={t.bar.words}
              ghost={t.bar.faded ? Math.round(t.bar.at_last_check * 100) : undefined}
            />
          )}
          {onRoad && (
            <>
              <ProofConditions p={p} />
              <p className="text-xs text-muted-foreground">
                <span className="num font-mono text-foreground">{Math.round(share * 100)}%</span> of the road to proven.{" "}
                {proofLeft(p)}
              </p>
            </>
          )}
          {t.state === "proven" && (
            <p className="text-xs text-muted-foreground">
              Proven by your answers. It comes back once as a quick review.
            </p>
          )}
          {p.last_missed && t.state === "practising" && (
            <p className="text-xs text-muted-foreground">
              Your last answer here was a miss, so proof waits for the next one right.
            </p>
          )}
        </div>
      )}
    </div>
  )
}

export default function YouPage() {
  const { sid } = useStudent()
  const { data, error, reload } = useApi<Model>(`students/${sid}/model`, { refreshOnFocus: true })
  const { data: pts } = useApi<Points>(`students/${sid}/progress`, { refreshOnFocus: true })
  const [filter, setFilter] = React.useState("goal")
  useDockContext({ screen: "you" })

  if (error) return <ErrorState error={error} onRetry={reload} />
  if (!data) return <Loading step="Reading your answers and what they show…" />

  const rows = data.topics.filter((t) =>
    filter === "all" ? true : filter === "goal" ? t.for_goal : t.state === filter
  )
  const counts = data.topics.reduce<Record<string, number>>((a, t) => ({ ...a, [t.state]: (a[t.state] ?? 0) + 1 }), {})
  const r = data.readiness
  const practisingRows = data.topics.filter((t) => t.state === "practising")
  const closest = [...practisingRows].sort((a, b) => proofShare(b.progress) - proofShare(a.progress)).slice(0, 3)
  const almost = practisingRows.filter((t) => proofShare(t.progress) >= 0.9).length

  return (
    <div className="grid gap-6 lg:grid-cols-[minmax(0,1fr)_340px]">
      <section className="flex flex-col gap-4" aria-labelledby="you-h">
        <div className="flex flex-col gap-1">
          <h1 id="you-h" className="text-xl font-semibold tracking-tight">
            What you know
          </h1>
          <p className="text-sm text-muted-foreground">
            Built from your answers. A topic is proven when you&apos;ve taken enough checks, got different
            ones right, and your ability estimate clears the bar.
          </p>
        </div>
        <dl className="grid grid-cols-2 rounded-md border bg-card sm:grid-cols-4 sm:divide-x [&>div:nth-child(-n+2)]:border-b sm:[&>div:nth-child(-n+2)]:border-b-0 [&>div:nth-child(odd)]:border-r sm:[&>div:nth-child(odd)]:border-r-0">
          {(["proven", "practising", "you_said_so", "review_due"] as const).map((s) => (
            <div key={s} className="flex items-baseline justify-between gap-2 px-3 py-2">
              <dt className="flex items-center gap-1.5 text-xs text-muted-foreground">
                <StatusGlyph state={GLYPH[s]} />
                {PROOF[s].label}
              </dt>
              <dd className="num font-mono text-base font-medium">{counts[s] ?? 0}</dd>
            </div>
          ))}
        </dl>
        {closest.length > 0 && (
          <section aria-labelledby="closest-h" className="rounded-md border bg-card">
            <div className="flex flex-col gap-0.5 border-b px-3 py-2">
              <h2 id="closest-h" className="text-sm font-semibold">
                Closest to proven
              </h2>
              <p className="text-xs text-muted-foreground">
                {closest.filter((t) => proofShare(t.progress) >= 0.9).length > 0
                  ? "One short check on any of these could prove it."
                  : "Most proof so far. These are likely to turn proven first."}
              </p>
            </div>
            <ul>
              {closest.map((t) => {
                const share = proofShare(t.progress)
                return (
                  <li key={t.topic} className="flex flex-col gap-1 border-b px-3 py-2 last:border-b-0">
                    <div className="flex items-center gap-2 text-sm">
                      <StatusGlyph state="practising" />
                      <span className="min-w-0 flex-1 truncate font-medium">{t.name}</span>
                      <span
                        role="meter"
                        aria-label={`${t.name}: ${Math.round(share * 100)}% of the road to proven`}
                        aria-valuemin={0}
                        aria-valuemax={100}
                        aria-valuenow={Math.round(share * 100)}
                        className="relative hidden h-1 w-24 overflow-hidden rounded-full bg-muted sm:block"
                      >
                        <span
                          className="absolute inset-y-0 left-0 bg-amber-500 transition-[width] duration-200 ease-out motion-reduce:transition-none"
                          style={{ width: `${share * 100}%` }}
                        />
                      </span>
                      <span className="num w-10 text-right font-mono text-xs text-muted-foreground">
                        {Math.round(share * 100)}%
                      </span>
                    </div>
                    <p className="pl-5.5 text-xs text-muted-foreground">{proofLeft(t.progress)}</p>
                  </li>
                )
              })}
            </ul>
          </section>
        )}
        <ReadyNextGroup sid={sid} />
        <ToggleGroup
          aria-label="Filter topics"
          variant="outline"
          size="sm"
          value={[filter]}
          onValueChange={(v) => v[0] && setFilter(v[0])}
          className="flex-wrap"
        >
          {FILTERS.map((f) => (
            <ToggleGroupItem key={f.v} value={f.v}>
              {f.label}
            </ToggleGroupItem>
          ))}
        </ToggleGroup>
        {rows.length ? (
          <ul className="flex flex-col divide-y rounded-md border bg-card">
            {rows.map((t) => (
              <li key={t.topic}>
                <TopicRowView t={t} />
              </li>
            ))}
          </ul>
        ) : (
          <Empty className="rounded-md border">
            <EmptyHeader>
              <EmptyTitle>Nothing here yet</EmptyTitle>
              <EmptyDescription>Answer a block of questions and topics show up here as evidence comes in.</EmptyDescription>
            </EmptyHeader>
          </Empty>
        )}
        {r.has_topic_map && (
          <p className="text-xs text-muted-foreground">
            <span className="num font-mono">{data.goal_topics_untouched.toLocaleString()}</span> of the{" "}
            <span className="num font-mono">{r.topics.toLocaleString()}</span> topics your goal needs
            have no evidence yet. The plan gets to them over the semesters.
          </p>
        )}
      </section>

      <aside className="flex flex-col gap-4" aria-label="Evidence and memory">
        {pts && (
          <Card>
            <CardHeader>
              <CardTitle className="text-sm font-semibold">Proof by day</CardTitle>
              <CardDescription>A square fills when you pass a check that day.</CardDescription>
            </CardHeader>
            <CardContent className="flex flex-col gap-3">
              <StreakPoints p={pts} />
              <Heatmap p={pts} />
            </CardContent>
          </Card>
        )}
        <Card>
          <CardHeader>
            <CardDescription className="text-xs">Ready for {r.goal}</CardDescription>
            <CardTitle className="num font-mono text-xl font-medium">
              {r.has_topic_map ? pct(r.proven_share) : "Not measured"}
            </CardTitle>
          </CardHeader>
          <CardContent className="flex flex-col gap-2">
            <div className="flex h-1 overflow-hidden rounded-full bg-muted" role="img"
              aria-label={`${r.proven} proven and ${r.practising} in progress of ${r.topics} goal topics`}>
              <div className="h-full bg-[var(--proof-proven)]" style={{ width: `${r.proven_share * 100}%` }} />
              <div className="h-full bg-amber-500/70" style={{ width: `${r.topics ? (r.practising / r.topics) * 100 : 0}%` }} />
            </div>
            <p className="num font-mono text-xs text-muted-foreground">
              {r.proven} proven · {r.practising} in progress · {r.topics.toLocaleString()} in all
            </p>
          </CardContent>
        </Card>
        <Milestones items={milestones(pts, counts.proven ?? 0, counts.practising ?? 0, almost)} />

        <Card>
          <CardHeader>
            <CardTitle className="text-sm font-semibold">Your latest answers</CardTitle>
            <CardDescription>The evidence everything above is built on.</CardDescription>
          </CardHeader>
          <CardContent>
            {data.evidence.length ? (
              <ul className="flex flex-col divide-y text-xs">
                {data.evidence.slice(0, 12).map((e) => (
                  <li key={e.event_id} className="flex min-h-8 items-center gap-2 py-1">
                    {e.score >= 50 ? (
                      <CheckIcon className="size-3.5 shrink-0 text-[var(--proof-proven)]" strokeWidth={1.5} aria-hidden />
                    ) : (
                      <XIcon className="size-3.5 shrink-0 text-muted-foreground" strokeWidth={1.5} aria-hidden />
                    )}
                    <span className="min-w-0 flex-1 truncate">{e.topic_name}</span>
                    <span className="num shrink-0 font-mono text-muted-foreground">{dayLabel(e.day)}</span>
                    <span
                      className={cn(
                        "w-12 shrink-0 text-right",
                        e.score >= 50 ? "text-[var(--proof-proven)]" : "text-muted-foreground"
                      )}
                    >
                      {e.score >= 50 ? "Right" : "Missed"}
                    </span>
                  </li>
                ))}
              </ul>
            ) : (
              <p className="text-sm text-muted-foreground">No answers yet.</p>
            )}
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <CardTitle className="text-sm font-semibold">What the Professor remembers</CardTitle>
            <CardDescription>Only what you told it to. Forget anything, any time.</CardDescription>
          </CardHeader>
          <CardContent>
            {data.memory.length ? (
              <ItemGroup className="gap-1">
                {data.memory.map((m) => (
                  <Item key={m.id} size="xs" variant="muted">
                    <ItemContent>
                      <ItemTitle className="text-sm font-normal">{m.fact}</ItemTitle>
                      <ItemDescription className="text-xs">{m.source}</ItemDescription>
                    </ItemContent>
                    <ItemActions>
                      <Button
                        variant="ghost"
                        size="icon-sm"
                        aria-label={`Forget: ${m.fact}`}
                        onClick={async () => {
                          await del(`students/${sid}/memory/${m.id}`)
                          toast.success("Forgotten.")
                          refreshAll()
                        }}
                      >
                        <Trash2Icon strokeWidth={1.5} />
                      </Button>
                    </ItemActions>
                  </Item>
                ))}
              </ItemGroup>
            ) : (
              <p className="text-sm text-muted-foreground">
                Nothing yet. Tell the Professor &ldquo;remember that…&rdquo; and it shows here.
              </p>
            )}
          </CardContent>
        </Card>
      </aside>
    </div>
  )
}
