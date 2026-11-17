"use client"

import * as React from "react"
import { CheckIcon, Trash2Icon, XIcon } from "lucide-react"
import { toast } from "sonner"

import { Badge } from "@/components/ui/badge"
import { Button } from "@/components/ui/button"
import { Card, CardAction, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card"
import { Empty, EmptyDescription, EmptyHeader, EmptyTitle } from "@/components/ui/empty"
import { Item, ItemActions, ItemContent, ItemDescription, ItemGroup, ItemTitle } from "@/components/ui/item"
import { ToggleGroup, ToggleGroupItem } from "@/components/ui/toggle-group"
import { Tooltip, TooltipContent, TooltipTrigger } from "@/components/ui/tooltip"
import { PROOF, ProofBadge } from "@/components/funda/proof"
import { ReadyNextGroup } from "@/components/funda/ready-next"
import { StrengthBar } from "@/components/funda/strength-bar"
import { ErrorState, Loading } from "@/components/funda/states"
import { useDockContext, useStudent } from "@/components/funda/student-context"
import { dayLabel, del, pct, type Model, type TopicRow } from "@/lib/api"
import { refreshAll, useApi } from "@/lib/use-api"
import { Heatmap, StreakPoints } from "@/components/funda/progress-bits"
import { Buddy } from "@/components/funda/buddy"
import { Milestones, ProofRoad, milestones, proofLeft, proofShare } from "@/components/funda/celebrate"
import type { Points } from "@/lib/api"

const FILTERS = [
  { v: "goal", label: "For your goal" },
  { v: "all", label: "Everything" },
  { v: "proven", label: "Proven" },
  { v: "practising", label: "Practising" },
  { v: "you_said_so", label: "You said so" },
]

function TopicCard({ t }: { t: TopicRow }) {
  const p = t.progress
  return (
    <Card size="sm">
      <CardHeader>
        <CardTitle className="text-sm leading-snug">{t.name}</CardTitle>
        <CardDescription className="flex flex-wrap items-center gap-x-2 gap-y-1">
          <Tooltip>
            <TooltipTrigger render={<span className="cursor-help" />}>
              <ProofBadge state={t.state} />
            </TooltipTrigger>
            <TooltipContent>{PROOF[t.state].hint}</TooltipContent>
          </Tooltip>
          {t.for_goal && <span className="text-xs">your goal needs this</span>}
          {t.claimed_level !== null && t.state === "you_said_so" && (
            <span className="text-xs">you said {t.claimed_level >= 0.6 ? "you know it well" : t.claimed_level >= 0.4 ? "you know some" : "you're new to it"}</span>
          )}
        </CardDescription>
        {t.strength && (
          <CardAction>
            <Badge variant="outline" className="text-xs">
              {t.state === "you_said_so" ? "not checked yet" : `${t.strength} evidence`}
            </Badge>
          </CardAction>
        )}
      </CardHeader>
      {t.bar && (
        <CardContent>
          <StrengthBar bar={t.bar} />
        </CardContent>
      )}
      {(t.state === "practising" || t.state === "proven" || t.state === "review_due") && (
        <CardContent className="flex flex-col gap-2">
          {t.state === "proven" ? (
            <p className="flex items-center gap-1.5 text-sm text-[var(--proof-proven)]">
              <CheckIcon className="size-4" /> Proven by your answers. It comes back once as a quick review.
            </p>
          ) : (
            <ProofRoad p={p} />
          )}
          {p.last_missed && t.state === "practising" && (
            <p className="text-xs text-muted-foreground sm:col-span-3">
              Your last answer here was a miss, so proof waits for the next one right.
            </p>
          )}
        </CardContent>
      )}
    </Card>
  )
}

export default function YouPage() {
  const { sid } = useStudent()
  const { data, error, reload } = useApi<Model>(`students/${sid}/model`)
  const { data: pts } = useApi<Points>(`students/${sid}/progress`)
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
          <h1 id="you-h" className="text-3xl font-semibold">
            What you know
          </h1>
          <p className="text-sm text-muted-foreground">
            Built from your answers. A topic is proven when you&apos;ve taken enough checks, got different
            ones right, and your ability estimate clears the bar.
          </p>
        </div>
        <dl className="grid grid-cols-2 gap-2 sm:grid-cols-4">
          {(["proven", "practising", "you_said_so", "review_due"] as const).map((s) => (
            <div key={s} className="rounded-lg border bg-card p-3">
              <dt>
                <ProofBadge state={s} />
              </dt>
              <dd className="num mt-1 font-heading text-2xl font-semibold">{counts[s] ?? 0}</dd>
            </div>
          ))}
        </dl>
        {closest.length > 0 && (
          <Card className="border-[color-mix(in_oklab,var(--proof-practising)_45%,transparent)]">
            <CardHeader>
              <CardTitle className="flex items-center gap-2 text-base">
                <Buddy mood="happy" size={40} /> Closest to proven
              </CardTitle>
              <CardDescription>
                {closest.filter((t) => proofShare(t.progress) >= 0.9).length > 0
                  ? "One push away. A short check on any of these could prove it."
                  : "These have the most proof so far. Keep going and they'll be the first to turn green."}
              </CardDescription>
            </CardHeader>
            <CardContent className="flex flex-col gap-3">
              {closest.map((t) => (
                <div key={t.topic} className="flex flex-col gap-1">
                  <div className="flex items-baseline justify-between gap-3 text-sm">
                    <span className="font-semibold">{t.name}</span>
                    <span className="num text-xs text-muted-foreground">{Math.round(proofShare(t.progress) * 100)}%</span>
                  </div>
                  <div className="h-2 overflow-hidden rounded-full bg-muted">
                    <div
                      className="h-full rounded-full bg-[var(--proof-practising)] transition-[width] duration-700 ease-out"
                      style={{ width: `${proofShare(t.progress) * 100}%` }}
                    />
                  </div>
                  <p className="text-xs text-muted-foreground">{proofLeft(t.progress)}</p>
                </div>
              ))}
            </CardContent>
          </Card>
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
          <ul className="flex flex-col gap-2">
            {rows.map((t) => (
              <li key={t.topic}>
                <TopicCard t={t} />
              </li>
            ))}
          </ul>
        ) : (
          <Empty className="border">
            <EmptyHeader>
              <EmptyTitle>Nothing here yet</EmptyTitle>
              <EmptyDescription>Answer a block of questions and topics show up here as evidence comes in.</EmptyDescription>
            </EmptyHeader>
          </Empty>
        )}
        {r.has_topic_map && (
          <p className="num text-xs text-muted-foreground">
            {data.goal_topics_untouched.toLocaleString()} of the {r.topics.toLocaleString()} topics your goal needs
            have no evidence yet. The plan gets to them over the semesters.
          </p>
        )}
      </section>

      <aside className="flex flex-col gap-6" aria-label="Evidence and memory">
        {pts && (
          <Card>
            <CardHeader>
              <CardTitle className="text-base">Proof by day</CardTitle>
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
            <CardDescription>Ready for {r.goal}</CardDescription>
            <CardTitle className="num font-heading text-2xl">{r.has_topic_map ? pct(r.proven_share) : "Not measured"}</CardTitle>
          </CardHeader>
          <CardContent className="flex flex-col gap-2">
            <div className="flex h-2.5 overflow-hidden rounded-full bg-muted" role="img"
              aria-label={`${r.proven} proven and ${r.practising} in progress of ${r.topics} goal topics`}>
              <div className="h-full bg-primary" style={{ width: `${r.proven_share * 100}%` }} />
              <div className="h-full bg-[var(--proof-practising)] opacity-70" style={{ width: `${r.topics ? (r.practising / r.topics) * 100 : 0}%` }} />
            </div>
            <p className="num text-xs text-muted-foreground">
              {r.proven} proven · {r.practising} in progress · {r.topics.toLocaleString()} in all
            </p>
          </CardContent>
        </Card>
        <Milestones items={milestones(pts, counts.proven ?? 0, counts.practising ?? 0, almost)} />

        <Card>
          <CardHeader>
            <CardTitle className="text-base">Your latest answers</CardTitle>
            <CardDescription>The evidence everything above is built on.</CardDescription>
          </CardHeader>
          <CardContent>
            {data.evidence.length ? (
              <ItemGroup className="gap-1">
                {data.evidence.slice(0, 12).map((e) => (
                  <Item key={e.event_id} size="xs">
                    <ItemContent>
                      <ItemTitle className="line-clamp-1 text-xs">{e.topic_name}</ItemTitle>
                      <ItemDescription className="num text-xs">{dayLabel(e.day)}</ItemDescription>
                    </ItemContent>
                    <ItemActions>
                      {e.score >= 50 ? (
                        <span className="flex items-center gap-1 text-xs text-proof-proven">
                          <CheckIcon className="size-3.5" aria-hidden /> Right
                        </span>
                      ) : (
                        <span className="flex items-center gap-1 text-xs text-destructive">
                          <XIcon className="size-3.5" aria-hidden /> Missed
                        </span>
                      )}
                    </ItemActions>
                  </Item>
                ))}
              </ItemGroup>
            ) : (
              <p className="text-sm text-muted-foreground">No answers yet.</p>
            )}
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <CardTitle className="text-base">What the Professor remembers</CardTitle>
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
                        <Trash2Icon />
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
