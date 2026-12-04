"use client"

import * as React from "react"
import Link from "next/link"
import {
  ArrowRightIcon,
  BookOpenIcon,
  ClockIcon,
  ExternalLinkIcon,
  InfoIcon,
  RotateCcwIcon,
} from "lucide-react"

import { Alert, AlertDescription, AlertTitle } from "@/components/ui/alert"
import { Badge } from "@/components/ui/badge"
import { Button } from "@/components/ui/button"
import {
  Card,
  CardAction,
  CardContent,
  CardDescription,
  CardFooter,
  CardHeader,
  CardTitle,
} from "@/components/ui/card"
import {
  Empty,
  EmptyContent,
  EmptyDescription,
  EmptyHeader,
  EmptyTitle,
} from "@/components/ui/empty"
import {
  Item,
  ItemActions,
  ItemContent,
  ItemDescription,
  ItemGroup,
  ItemTitle,
} from "@/components/ui/item"
import { ChangeCard } from "@/components/funda/change-card"
import { StatusGlyph } from "@/components/funda/path-view"
import { ErrorState, Loading } from "@/components/funda/states"
import { BuddySays, homeLine } from "@/components/funda/buddy"
import {
  OutsideSteps,
  Ring,
  StreakPoints,
} from "@/components/funda/progress-bits"
import { useDockContext, useStudent } from "@/components/funda/student-context"
import {
  dayLabel,
  pct,
  type Block,
  type Readiness,
  type Today,
} from "@/lib/api"
import type { Nudge } from "@/lib/api"
import { useApi } from "@/lib/use-api"
import { api } from "@/lib/api"
import { focusMove, useScreenActions } from "@/lib/copilot/registry"
import { cn } from "@/lib/utils"

const MINUTES = [15, 30, 60, 90]
const TIME_WORDS: Record<number, string> = {
  15: "a short break",
  30: "a bus ride",
  60: "an evening slot",
  90: "a long sit",
}

/** A segmented control built on native radios: arrow keys move between options for free. */
function TimePicker({ value, onChange }: { value: number; onChange: (m: number) => void }) {
  return (
    <fieldset className="flex flex-col items-start gap-1 sm:items-end">
      <legend className="sr-only">How long have you got?</legend>
      <span aria-hidden className="text-xs text-muted-foreground">
        How long have you got?
      </span>
      <div className="inline-flex rounded-md border bg-muted/50 p-0.5">
        {MINUTES.map((m) => (
          <label
            key={m}
            title={TIME_WORDS[m]}
            className={cn(
              "relative flex h-7 cursor-pointer items-center rounded-[4px] px-2.5 text-xs text-muted-foreground transition-colors duration-150 select-none hover:text-foreground has-[:focus-visible]:outline-2 has-[:focus-visible]:outline-ring",
              value === m && "bg-background font-medium text-foreground shadow-xs"
            )}
          >
            <input
              type="radio"
              name="minutes"
              value={m}
              checked={value === m}
              onChange={() => onChange(m)}
              aria-label={`${m} minutes, ${TIME_WORDS[m]}`}
              className="sr-only"
            />
            <span className="num font-mono">{m}</span>&nbsp;min
          </label>
        ))}
      </div>
    </fieldset>
  )
}

/** Anki-style counts: what is waiting, what is done, what is proven. Numbers first. */
function CountStrip({ data }: { data: Today }) {
  const done = data.blocks_total - data.blocks_open
  const r = data.readiness
  const cells: { label: string; value: React.ReactNode; tone: string }[] = [
    {
      label: "Due for review",
      value: data.reviews_due.length,
      tone: data.reviews_due.length ? "text-sky-600 dark:text-sky-400" : "text-muted-foreground",
    },
    {
      label: "This week done",
      value: (
        <>
          {done}
          <span className="text-muted-foreground">/{data.blocks_total}</span>
        </>
      ),
      tone: "text-foreground",
    },
    {
      // LeetCode-style: show the work under way, not only the strict count (a wall of zeros reads as "nothing done")
      label: "In progress",
      value: r.has_topic_map ? r.practising : "n/a",
      tone: r.practising ? "text-amber-600 dark:text-amber-400" : "text-muted-foreground",
    },
    {
      label: "Proven",
      value: r.has_topic_map ? r.proven : "n/a",
      tone: r.proven ? "text-[var(--proof-proven)]" : "text-muted-foreground",
    },
  ]
  return (
    <dl className="grid grid-cols-2 divide-x rounded-md border bg-card sm:grid-cols-4">
      {cells.map((c) => (
        <div key={c.label} className="flex flex-col gap-0.5 px-3 py-2">
          <dt className="text-xs text-muted-foreground">{c.label}</dt>
          <dd className={cn("num font-mono text-lg leading-6 font-medium", c.tone)}>{c.value}</dd>
        </div>
      ))}
    </dl>
  )
}

function Materials({ block }: { block: Block }) {
  if (!block.recommended?.length) return null
  return (
    <div className="flex flex-col gap-2">
      <p className="text-xs font-medium text-muted-foreground">
        To read or watch first
      </p>
      <ul className="flex flex-col gap-1">
        {block.recommended.slice(0, 3).map((r) => (
          <li key={r.url}>
            <a
              href={r.url}
              target="_blank"
              rel="noreferrer noopener"
              className="inline-flex items-center gap-1.5 text-sm underline-offset-4 hover:underline"
            >
              <BookOpenIcon
                className="size-3.5 shrink-0 text-muted-foreground"
                aria-hidden
              />
              <span className="line-clamp-1">{r.title}</span>
              <ExternalLinkIcon
                className="size-3 shrink-0 text-muted-foreground"
                aria-label="opens in a new tab"
              />
            </a>
          </li>
        ))}
      </ul>
    </div>
  )
}

function StepCard({ sid, step }: { sid: string; step: Block }) {
  // An exercise and a quiz can wrap the same question; count each question once, as the practice screen shows it.
  const qs = step.items.filter(
    (i) => i.activity === "quiz_item" || i.activity === "active_exercise"
  )
  const n = new Set(
    qs.map((q) => q.id.replace(/^(ex|quiz)_/, "").split("__")[0])
  ).size
  return (
    <Card className="ring-2 ring-primary/25" data-ai-id="today.next">
      <CardHeader>
        <CardDescription className="min-w-0 text-xs [overflow-wrap:anywhere]">
          <span className="font-medium text-primary">Your next step</span> · {step.reason_words}
        </CardDescription>
        <CardTitle className="min-w-0 text-xl leading-tight font-semibold tracking-tight [overflow-wrap:anywhere]">
          {step.topic_name}
        </CardTitle>
        <CardAction>
          <Badge variant="outline" className="num rounded-[4px] font-mono">
            <ClockIcon data-icon="inline-start" strokeWidth={1.5} />
            {step.minutes} min
          </Badge>
        </CardAction>
      </CardHeader>
      <CardContent className="flex flex-col gap-4">
        <p className="text-sm text-muted-foreground">
          {n > 0
            ? `${n} question${n === 1 ? "" : "s"} to show what you know. Graded here; the plan re-plans when you submit.`
            : "Material to read. No questions are on file for this topic yet."}
        </p>
        <Materials block={step} />
      </CardContent>
      <CardFooter>
        <Button render={<Link href={`/s/${sid}/practise/${step.topic}`} />}>
          Start
          <ArrowRightIcon data-icon="inline-end" strokeWidth={1.5} />
        </Button>
      </CardFooter>
    </Card>
  )
}

function ReadinessCard({ r }: { r: Readiness }) {
  // HOME-05: the ring is the real scoreboard (PTS-13). A goal whose material is all outside shows its outside steps.
  const outside = r.outside_total ?? 0
  const share = r.has_topic_map
    ? r.proven_share
    : outside
      ? (r.outside_done ?? 0) / outside
      : 0
  return (
    <Card>
      <CardHeader>
        <CardDescription className="text-xs">Ready for your goal</CardDescription>
        <CardTitle className="text-base font-semibold tracking-tight">{r.goal}</CardTitle>
      </CardHeader>
      <CardContent className="flex flex-col items-center gap-3">
        {r.has_topic_map || outside ? (
          <>
            <Ring
              value={share}
              extra={r.has_topic_map && r.topics ? r.practising / r.topics : 0}
              label={pct(share)}
              sub={r.has_topic_map ? "proven" : "outside steps done"}
            />
            <p className="num text-center font-mono text-xs">
              {r.has_topic_map ? (
                <>
                  <span className="font-medium">{r.proven}</span> of{" "}
                  {r.topics.toLocaleString()} topics proven
                  {r.practising > 0 && (
                    <span className="text-muted-foreground">
                      {" "}
                      · {r.practising} in progress
                    </span>
                  )}
                </>
              ) : (
                <>
                  <span className="font-medium">{r.outside_done ?? 0}</span> of{" "}
                  {outside} outside steps done
                </>
              )}
            </p>
            <p className="text-center text-xs text-muted-foreground">
              {r.has_topic_map
                ? "Proven means your answers met the bar. That takes a few checks per topic, so this moves slowly."
                : "These are ticked by you, so they count as “you said so” until a check exists for them."}
            </p>
          </>
        ) : (
          <Alert>
            <InfoIcon />
            <AlertTitle>We can&apos;t measure this goal yet</AlertTitle>
            <AlertDescription>
              There&apos;s no topic map for {r.goal.toLowerCase()} on file, so
              the plan follows your compulsory courses. Switch goal from the
              Plan screen, or ask the Professor what&apos;s possible.
            </AlertDescription>
          </Alert>
        )}
      </CardContent>
    </Card>
  )
}

export default function TodayPage() {
  const { sid, setDockOpen } = useStudent()
  const [minutes, setMinutes] = React.useState(30)
  const { data, error, loading, reload } = useApi<Today>(
    `students/${sid}/today?minutes=${minutes}`,
    { refreshOnFocus: true }
  )
  useDockContext({ screen: "today", topic: data?.step?.topic })
  useScreenActions([focusMove("today", "Highlight the next step card")])

  if (error) return <ErrorState error={error} onRetry={reload} />
  if (!data) return <Loading step="Working out your next step…" />

  const done = data.blocks_total - data.blocks_open
  return (
    <div className="grid gap-6 lg:grid-cols-[minmax(0,1fr)_340px]">
      <section className="flex flex-col gap-4" aria-labelledby="today-h">
        <div className="flex flex-wrap items-end justify-between gap-3">
          <div className="flex flex-col gap-1">
            <div className="flex items-baseline gap-2">
              <h1 id="today-h" className="text-xl font-semibold tracking-tight">
                Today
              </h1>
              <span className="num font-mono text-xs text-muted-foreground">
                {dayLabel(data.day)}
              </span>
            </div>
            <StreakPoints p={data.progress} />
            {/* the run is said once, in the note below; this line only covers a plan with no checks yet */}
            {!(data.blocks_total > 0 || data.progress.points > 0) && (
              <p className="text-xs text-muted-foreground">Points and runs start when your plan has checks for you.</p>
            )}
          </div>
          <TimePicker value={minutes} onChange={setMinutes} />
        </div>

        <CountStrip data={data} />

        {(() => {
          const g = homeLine(data.progress, data.student.name, data.blocks_total > 0)
          return <BuddySays mood={g.mood}>{g.text}</BuddySays>
        })()}

        <div
          aria-busy={loading}
          className={
            loading ? "opacity-70 transition-opacity" : "transition-opacity"
          }
        >
          {data.step ? (
            <StepCard sid={sid} step={data.step} />
          ) : !data.coverage.covered ? (
            <Empty className="rounded-md border">
              <EmptyHeader>
                <EmptyTitle>We can&apos;t plan this goal yet</EmptyTitle>
                <EmptyDescription>{data.coverage.missing}</EmptyDescription>
              </EmptyHeader>
              <EmptyContent className="max-w-xl">
                {data.coverage.electives.length > 0 && (
                  <div className="flex flex-col gap-2 text-left">
                    <p className="text-sm font-medium">
                      Electives in the catalogue that fit a{" "}
                      {data.coverage.goal.toLowerCase()} path
                    </p>
                    <ul className="flex flex-wrap gap-1.5">
                      {data.coverage.electives.map((e) => (
                        <li key={e.code}>
                          <Badge variant="secondary">
                            <span className="font-mono">{e.code}</span> {e.name}
                          </Badge>
                        </li>
                      ))}
                    </ul>
                    <p className="text-xs text-muted-foreground">
                      Picked by department, not by a skill map. Check
                      eligibility and slots with your department.
                    </p>
                  </div>
                )}
                <div className="flex flex-wrap justify-center gap-2">
                  <Button
                    render={<Link href={`/s/${sid}/plan?tab=semester`} />}
                    nativeButton={false}
                  >
                    Switch goal
                  </Button>
                  <Button
                    variant="outline"
                    onClick={() => setDockOpen(true)}
                  >
                    Ask the Professor what&apos;s possible
                  </Button>
                </div>
              </EmptyContent>
            </Empty>
          ) : data.blocks_total === 0 && data.outside.length > 0 ? (
            <Empty className="rounded-md border">
              <EmptyHeader>
                <EmptyTitle>Your next step is outside Funda</EmptyTitle>
                <EmptyDescription>
                  Your goal&apos;s material lives with outside sources this
                  week, so there&apos;s nothing to check here yet. Start with{" "}
                  {data.outside.find((o) => !o.done)?.name ?? "the steps below"}
                  .
                </EmptyDescription>
              </EmptyHeader>
            </Empty>
          ) : (
            <Empty className="rounded-md border">
              <EmptyHeader>
                <EmptyTitle>This week&apos;s checks are done</EmptyTitle>
                <EmptyDescription>
                  Next week&apos;s plan starts when the week turns. In this
                  demo, move the clock from Admin.
                </EmptyDescription>
              </EmptyHeader>
              <EmptyContent>
                <Button render={<Link href={`/admin?from=${sid}`} />}>
                  Open the time machine
                </Button>
              </EmptyContent>
            </Empty>
          )}
        </div>

        {data.alternatives.length > 0 && (
          <div className="flex flex-col gap-2">
            <h2 className="text-xs font-medium text-muted-foreground">
              Or, instead
            </h2>
            <ItemGroup className="gap-0 overflow-hidden rounded-md border bg-card">
              {data.alternatives.map((b) => (
                <Item
                  key={b.topic}
                  size="sm"
                  className="rounded-none border-0 border-b last:border-b-0"
                  render={<Link href={`/s/${sid}/practise/${b.topic}`} />}
                >
                  <ItemContent className="min-w-0 sm:flex-row sm:items-baseline sm:gap-2">
                    <ItemTitle className="truncate">{b.topic_name}</ItemTitle>
                    <ItemDescription className="truncate text-xs">
                      {b.reason_words}
                    </ItemDescription>
                  </ItemContent>
                  <ItemActions>
                    <span className="num font-mono text-xs text-muted-foreground">
                      {b.minutes} min
                    </span>
                    <ArrowRightIcon
                      className="size-4 text-muted-foreground"
                      aria-hidden
                    />
                  </ItemActions>
                </Item>
              ))}
            </ItemGroup>
          </div>
        )}

        {data.outside.length > 0 && (
          <div className="flex flex-col gap-3">
            <div className="flex flex-col gap-0.5">
              <h2 className="text-sm font-semibold">Outside steps this week</h2>
              <p className="text-sm text-muted-foreground">
                Your goal needs these, and the best material for them lives
                outside Funda. Tick one when you&apos;ve done it.
              </p>
            </div>
            <OutsideSteps
              sid={sid}
              steps={data.outside}
              limit={3}
              onChange={reload}
            />
            {data.outside.length > 3 && (
              <Button
                variant="link"
                className="self-start px-0"
                render={<Link href={`/s/${sid}/plan?tab=path`} />}
              >
                See all {data.outside.length} on your path
              </Button>
            )}
          </div>
        )}

        <NudgeLine sid={sid} />
        <HabitLine sid={sid} />

        <div className="flex flex-col gap-3">
          <h2 className="text-sm font-semibold">What changed in your plan</h2>
          {data.changes.length === 0 ? (
            <p className="text-sm text-muted-foreground">
              Nothing yet. Your first answers will move it.
            </p>
          ) : (
            <>
              {data.changes.slice(0, 2).map((c) => (
                <ChangeCard key={c.version} change={c} compact />
              ))}
              <Button
                variant="link"
                className="self-start px-0"
                render={<Link href={`/s/${sid}/plan?tab=history`} />}
              >
                See every change
              </Button>
            </>
          )}
        </div>
      </section>

      <aside className="flex flex-col gap-4" aria-label="Your week at a glance">
        <ReadinessCard r={data.readiness} />
        {data.blocks_total > 0 && (
          <Card>
            <CardHeader>
              <CardDescription className="text-xs">This week</CardDescription>
              <CardTitle className="text-sm font-medium">
                <span className="num font-mono">
                  {done} of {data.blocks_total}
                </span>{" "}
                topics done
              </CardTitle>
            </CardHeader>
            <CardContent className="flex flex-col gap-2">
              <div
                role="meter"
                aria-label="Topics done this week"
                aria-valuemin={0}
                aria-valuemax={data.blocks_total}
                aria-valuenow={done}
                className="h-1 overflow-hidden rounded-full bg-muted"
              >
                <div
                  className="h-full bg-[var(--proof-proven)] transition-[width] duration-200 ease-out motion-reduce:transition-none"
                  style={{ width: `${data.blocks_total ? (done / data.blocks_total) * 100 : 0}%` }}
                />
              </div>
              <p className="num text-xs text-muted-foreground">
                About {Math.round(data.week_minutes / 60)} hours planned, inside
                your {data.student.weekly_hours} h a week.
              </p>
            </CardContent>
            <CardFooter>
              <Button
                variant="outline"
                size="sm"
                render={<Link href={`/s/${sid}/plan?tab=week`} />}
              >
                See the week
              </Button>
            </CardFooter>
          </Card>
        )}
        {data.reviews_due.length > 0 && (
          <Card size="sm">
            <CardHeader>
              <CardTitle className="flex items-center gap-2 text-sm">
                <RotateCcwIcon className="size-3.5 text-sky-600 dark:text-sky-400" strokeWidth={1.5} aria-hidden />
                Reviews due
                <span className="num font-mono text-xs font-normal text-muted-foreground">
                  {data.reviews_due.length}
                </span>
              </CardTitle>
              <CardDescription>
                Proven before; worth a quick check that it still holds.
              </CardDescription>
            </CardHeader>
            <CardContent>
              <ul className="flex flex-col text-sm">
                {data.reviews_due.slice(0, 5).map((r) => (
                  <li key={r.topic} className="flex items-center gap-2 border-b py-1.5 last:border-b-0">
                    <StatusGlyph state="review" label="review due" />
                    <span className="truncate">{r.name ?? r.topic}</span>
                  </li>
                ))}
              </ul>
            </CardContent>
          </Card>
        )}
      </aside>
    </div>
  )
}


/** Part 4 §4.5: one line on the desk when the Professor has something to say; it opens the dock, never interrupts. */
function NudgeLine({ sid }: { sid: string }) {
  const { setDockOpen } = useStudent()
  const { data } = useApi<Nudge[]>(`students/${sid}/nudges`)
  const n = data?.[0]
  if (!n) return null
  return (
    <button
      type="button"
      onClick={() => setDockOpen(true)}
      className="rounded-lg border bg-muted/40 px-4 py-3 text-left text-sm hover:bg-muted"
    >
      <span className="font-medium">The Professor: </span>
      {n.text}
    </button>
  )
}


type Habits = { opted_in: boolean; weeks: unknown[]; line: string | null; offer?: string | null }

/** T227 / KNW-25: one habit pattern from the last 4 weeks, as a fact plus an offer. Only after the student opts in.
 *  Today card for now; it moves into the weekly reckoning once that screen exists (follow-up task). */
function HabitLine({ sid }: { sid: string }) {
  const { ask } = useStudent()
  const { data, reload } = useApi<Habits>(`students/${sid}/habits`)
  const key = `funda-habit-dismissed-${sid}`
  const [hidden, setHidden] = React.useState<string | null>(null)
  React.useEffect(() => setHidden(window.localStorage.getItem(key)), [key])
  if (!data) return null
  const setOn = async (on: boolean) => {
    await api(`students/${sid}/habits/opt-in`, { method: "POST", body: { on } })
    reload()
  }
  if (!data.opted_in) {
    return (
      <div className="flex items-center justify-between gap-3 rounded-lg border px-4 py-3 text-sm">
        <span className="text-muted-foreground">Weekly study patterns, from what you do here. Off until you turn it on.</span>
        <Button size="sm" variant="outline" onClick={() => setOn(true)}>Turn on</Button>
      </div>
    )
  }
  if (!data.line || hidden === data.line) return null
  const dismiss = () => {
    window.localStorage.setItem(key, data.line!)
    setHidden(data.line)
  }
  return (
    <div className="flex flex-col gap-2 rounded-lg border bg-muted/40 px-4 py-3 text-sm">
      <p>
        <span className="font-medium">Plux: </span>
        {data.line} {data.offer}
      </p>
      <div className="flex flex-wrap gap-2">
        <Button size="sm" onClick={() => { dismiss(); ask(`${data.line} ${data.offer} Yes, let's do that.`) }}>Yes</Button>
        <Button size="sm" variant="ghost" onClick={dismiss}>Not now</Button>
        <Button size="sm" variant="ghost" className="ml-auto text-muted-foreground" onClick={() => setOn(false)}>Turn off patterns</Button>
      </div>
    </div>
  )
}
