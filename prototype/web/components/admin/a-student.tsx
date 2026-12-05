"use client"

import * as React from "react"
import Link from "next/link"
import { useParams, useRouter, useSearchParams } from "next/navigation"
import { ArrowLeftIcon, CheckIcon, CircleHelpIcon, CircleIcon, FastForwardIcon, XIcon } from "lucide-react"
import { toast } from "sonner"

import { Badge } from "@/components/ui/badge"
import { Button } from "@/components/ui/button"
import { Spinner } from "@/components/ui/spinner"
import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/ui/tabs"
import { ErrorState, Loading } from "@/components/funda/states"
import { ColumnChart, LineChart, StatTile, fmt } from "@/components/admin/charts"
import { DigestCard, Empty, PageHead, Section, Tip } from "@/components/admin/a-shared"
import { EditTab } from "@/components/admin/a-edit"
import { TurnsTab } from "@/components/admin/a-turns"
import { LiveJourney } from "@/components/admin/a-live"
import { dayPoints, hourBins } from "@/components/admin/a-students"
import {
  NOT_LOGGED,
  clock,
  pctOf,
  type CheckRow,
  type Digest,
  type FastForward,
  type Journey,
  type OnboardingStep,
  type PatternOne,
  type TimelineChange,
} from "@/lib/admin-a"
import { dayLabel, post } from "@/lib/api"
import { refreshAll, useApi } from "@/lib/use-api"

const TABS = ["journey", "onboarding", "behaviour", "turns", "edit"] as const

function List({ title, items }: { title: string; items: string[] }) {
  if (!items.length) return null
  return (
    <details className="text-xs">
      <summary className="cursor-pointer select-none">
        <span className="font-medium">{title}</span> <span className="tabular-nums text-muted-foreground">({items.length})</span>
      </summary>
      <ul className="mt-1 ml-4 flex list-disc flex-col gap-0.5 text-muted-foreground">
        {items.slice(0, 40).map((x, i) => (
          <li key={i}>{x}</li>
        ))}
        {items.length > 40 && <li>and {items.length - 40} more</li>}
      </ul>
    </details>
  )
}

export function ChangeCard({ c }: { c: Pick<TimelineChange, "version" | "why"> & Partial<TimelineChange> }) {
  return (
    <div className="flex flex-col gap-1.5 rounded-lg border-l-4 bg-muted/50 p-3 text-sm" style={{ borderLeftColor: "var(--viz-2)" }}>
      <p className="flex flex-wrap items-center gap-2">
        <Badge>Plan changed to version {c.version}</Badge>
        {c.initial && <span className="text-xs text-muted-foreground">first plan</span>}
      </p>
      <p>{c.why}</p>
      <List title="Added" items={[...(c.added ?? []), ...(c.inserted ?? [])]} />
      <List title="Removed" items={[...(c.removed ?? []), ...(c.pruned ?? [])]} />
      {c.feedback && (
        <p className="flex items-center gap-1.5 text-xs">
          {c.feedback.verdict === "not_this" ? <XIcon className="size-3.5" /> : <CheckIcon className="size-3.5" />}
          <span className="font-medium">{c.feedback.verdict === "not_this" ? "The student said: Not this." : "The student said: Yes, this is right."}</span>
          {c.feedback.reason && <span className="text-muted-foreground">{c.feedback.reason}</span>}
        </p>
      )}
      {c.text && (
        <details className="text-xs text-muted-foreground">
          <summary className="cursor-pointer select-none">The full wording</summary>
          <p className="mt-1 max-h-48 overflow-y-auto whitespace-pre-wrap">{c.text}</p>
        </details>
      )}
    </div>
  )
}

function FastForwardBox({ sid }: { sid: string }) {
  const [busy, setBusy] = React.useState(false)
  const [out, setOut] = React.useState<FastForward | null>(null)
  const [err, setErr] = React.useState<string | null>(null)
  async function run() {
    setBusy(true)
    setErr(null)
    toast("Running 7 days on a copy…")
    try {
      setOut(await post<FastForward>(`admin/journey/${sid}/fast-forward`))
    } catch (e) {
      setErr((e as Error).message)
    } finally {
      setBusy(false)
    }
  }
  return (
    <div id="fast-forward" className="flex scroll-mt-20 flex-col gap-3 rounded-lg border p-3">
      <div className="flex flex-wrap items-center gap-3">
        <Button onClick={run} disabled={busy}>
          {busy ? <Spinner data-icon="inline-start" /> : <FastForwardIcon data-icon="inline-start" />}
          Dry run 7 days
        </Button>
        <span className="text-xs text-muted-foreground">Nothing is saved; the copy is thrown away after.</span>
      </div>
      {err && (
        <p role="alert" className="text-sm text-destructive">
          {err}
        </p>
      )}
      {out && (
        <div className="flex flex-col gap-3" role="status">
          <p className="text-sm font-medium">{out.line}</p>
          {out.change && <ChangeCard c={out.change} />}
          {out.why.length > 0 && (
            <ul className="ml-4 list-disc text-sm text-muted-foreground">
              {out.why.map((w, i) => (
                <li key={i}>{w}</li>
              ))}
            </ul>
          )}
          {out.week.length > 0 && (
            <details className="text-sm">
              <summary className="cursor-pointer select-none font-medium">
                The new week <span className="tabular-nums text-muted-foreground">({out.week.length} topics)</span>
              </summary>
              <ul className="mt-1 flex flex-col gap-0.5 text-muted-foreground">
                {(out.week as { topic: string; name: string; minutes: number; why: string }[]).map((w) => (
                  <li key={w.topic}>
                    {w.name} <span className="tabular-nums">({w.minutes} min)</span>: {w.why}
                  </li>
                ))}
              </ul>
            </details>
          )}
        </div>
      )}
    </div>
  )
}

function Journey_({ sid, j }: { sid: string; j: Journey }) {
  return (
    <div className="flex flex-col gap-4">
      <LiveJourney sid={sid} />
      <Section
        title="Dry run on a copy: the student doesn't change"
        hint="Lives 7 days on a throwaway copy to preview what the plan would do. The student app stays as it is."
      >
        <FastForwardBox sid={sid} />
      </Section>
      <Section title="What happened, in order" hint={j.line}>
        {j.timeline.length === 0 ? (
          <Empty>Nothing yet: no answers and no plan changes.</Empty>
        ) : (
          <ol className="flex flex-col gap-2">
            {j.timeline.map((t) =>
              t.kind === "change" ? (
                <li key={t.key}>
                  <ChangeCard c={t} />
                </li>
              ) : (
                <li key={t.key} className="flex flex-wrap items-center gap-x-3 gap-y-0.5 px-3 text-sm">
                  <span className="w-14 text-xs text-muted-foreground tabular-nums">day {Math.round(t.day * 10) / 10}</span>
                  <span className="inline-flex w-24 items-center gap-1 font-medium">
                    {t.dont_know ? <CircleHelpIcon className="size-3.5" /> : t.correct ? <CheckIcon className="size-3.5" /> : <XIcon className="size-3.5" />}
                    {t.dont_know ? "Don't know" : t.correct ? "Right" : "Wrong"}
                  </span>
                  <span className="min-w-0 flex-1 basis-40 truncate">{t.topic}</span>
                  <span className="text-xs text-muted-foreground tabular-nums">
                    {t.seconds === null ? "time not recorded" : `${Math.round(t.seconds)} s`}
                    {t.hints > 0 ? `, ${t.hints} hint${t.hints > 1 ? "s" : ""}` : ""}
                  </span>
                </li>
              )
            )}
          </ol>
        )}
      </Section>
    </div>
  )
}

function Option({ text, picked }: { text: string; picked: boolean }) {
  return (
    <li className={"flex items-start gap-2 rounded-md px-2 py-1 text-sm " + (picked ? "bg-muted font-medium" : "text-muted-foreground")}>
      {picked ? <CheckIcon className="mt-0.5 size-4 shrink-0" /> : <CircleIcon className="mt-0.5 size-4 shrink-0" />}
      <span className="min-w-0">{text}</span>
      {picked && <span className="ml-auto shrink-0 text-xs">Picked</span>}
    </li>
  )
}

const asList = (v: unknown): string[] => (Array.isArray(v) ? v.map(String) : v === null || v === undefined || v === "" ? [] : [String(v)])

function StepCard({ s }: { s: Extract<OnboardingStep, { step: string }> }) {
  const picked = asList(s.value)
  return (
    <li className="flex flex-col gap-2 rounded-lg border p-3">
      <div className="flex flex-wrap items-baseline gap-x-2">
        <h3 className="font-medium">{s.label}</h3>
        <span className="text-xs text-muted-foreground">{clock(s.at)}</span>
      </div>
      {s.question && <p className="text-sm">{s.question}</p>}
      {s.offered && s.options_recorded ? (
        s.offered.map((g) => (
          <div key={g.group} className="flex flex-col gap-1">
            {s.offered!.length > 1 && <p className="text-xs font-medium text-muted-foreground">{g.group}</p>}
            <ul className="flex flex-col gap-0.5">
              {g.options.map((o) => (
                <Option key={o.id} text={o.name} picked={picked.includes(o.id) || picked.includes(o.name)} />
              ))}
            </ul>
          </div>
        ))
      ) : (
        <p className="text-xs text-muted-foreground">{s.typed ? "Typed by the student." : "Options not recorded."}</p>
      )}
      {(s.typed || !s.offered || !s.options_recorded) && picked.length > 0 && (
        <p className="text-sm">
          <span className="text-muted-foreground">{s.typed ? "They typed: " : "Their answer: "}</span>
          <span className="whitespace-pre-wrap">{picked.join(", ")}</span>
        </p>
      )}
    </li>
  )
}

function CheckCard({ c }: { c: CheckRow }) {
  const result = c.dont_know ? "Don't know" : c.correct === null ? "Not graded" : c.correct ? "Right" : "Wrong"
  return (
    <li className="flex flex-col gap-2 rounded-lg border p-3">
      <div className="flex flex-wrap items-center gap-2 text-sm">
        <Badge variant="outline">
          {c.dont_know ? <CircleHelpIcon /> : c.correct ? <CheckIcon /> : <XIcon />}
          {result}
        </Badge>
        <span className="text-xs text-muted-foreground tabular-nums">{c.seconds === null ? "time not recorded" : `${Math.round(c.seconds)} s`}</span>
        {c.subject && <span className="text-xs text-muted-foreground">{c.subject}</span>}
      </div>
      <p className="text-sm">{c.question ?? "Question text not recorded."}</p>
      {c.options && c.options_recorded ? (
        <ul className="flex flex-col gap-0.5">
          {c.options.map((o, i) => (
            <Option key={i} text={o} picked={c.picked === i || c.picked === String(i)} />
          ))}
        </ul>
      ) : (
        <p className="text-xs text-muted-foreground">Options not recorded.</p>
      )}
    </li>
  )
}

function OnboardingTab({ j }: { j: Journey }) {
  const seed = j.onboarding.length > 0 && j.onboarding.every((s) => !("step" in s))
  return (
    <div className="flex flex-col gap-4">
      <Section title="Onboarding, step by step" hint={j.onboarding_meta ? `Started ${clock(j.onboarding_meta.started)}${j.onboarding_meta.finished ? `, finished ${clock(j.onboarding_meta.finished)}` : ", not finished"}${j.onboarding_meta.skipped ? ", check skipped" : ""}.` : undefined}>
        {j.onboarding.length === 0 ? (
          <Empty>No onboarding on record for this student.</Empty>
        ) : seed ? (
          <>
            <p className="text-sm text-muted-foreground">A simulated seed student: the profile below was given, not asked in the app.</p>
            <dl className="grid gap-x-6 gap-y-1 text-sm sm:grid-cols-[auto_1fr]">
              {(j.onboarding as { label: string; value: string }[]).map((s) => (
                <React.Fragment key={s.label}>
                  <dt className="text-muted-foreground">{s.label}</dt>
                  <dd>{s.value}</dd>
                </React.Fragment>
              ))}
            </dl>
          </>
        ) : (
          <ol className="flex flex-col gap-3">
            {j.onboarding.map((s, i) => ("step" in s ? <StepCard key={s.step + i} s={s} /> : null))}
          </ol>
        )}
      </Section>
      {j.onboarding_check.length > 0 && (
        <Section title="The check questions" hint="What was asked, every option, and what they picked.">
          <ol className="flex flex-col gap-3">
            {j.onboarding_check.map((c, i) => (
              <CheckCard key={c.item + i} c={c} />
            ))}
          </ol>
        </Section>
      )}
    </div>
  )
}

function BehaviourTab({ sid, synthetic }: { sid: string; synthetic: boolean }) {
  const { data, error, reload } = useApi<PatternOne>(`admin/patterns/${sid}`)
  if (error) return <ErrorState error={error} onRetry={reload} />
  if (!data) return <Loading step="Reading how they study…" />
  const m = data.metrics
  const none = m.answers.count === 0
  const why = synthetic ? NOT_LOGGED : "no answers yet"
  const val = (v: number | null, f: (x: number) => string, count: number) => (v === null || count === 0 ? "not recorded" : f(v))
  return (
    <div className="flex flex-col gap-4">
      <Section title={data.pattern.label} hint={data.line}>
        <p className="text-sm">
          <span className="text-muted-foreground">The rule: </span>
          {data.pattern.rule}
        </p>
        <p className="text-sm">
          <span className="text-muted-foreground">Why this student: </span>
          {data.pattern.why}
        </p>
        {none && <p className="text-xs text-muted-foreground">Numbers below say &quot;not recorded&quot; where there is nothing to count ({why}).</p>}
        <div className="grid grid-cols-2 gap-3 md:grid-cols-3">
          <StatTile label="Median seconds" value={val(m.median_seconds, (x) => `${Math.round(x)} s`, m.seconds_count)} sub={`${m.seconds_count} timed answers`} />
          <StatTile label="Hint rate" value={val(m.hint_rate.value, (x) => pctOf(x), m.hint_rate.count)} sub={`${m.hint_rate.count} answers`} />
          <StatTile label="Don't-know rate" value={val(m.dont_know_rate.value, (x) => pctOf(x), m.dont_know_rate.count)} sub={`${m.dont_know_rate.count} answers`} />
          <StatTile label="Longest right run" value={none ? "not recorded" : String(m.longest_run)} sub="in a row" />
          <StatTile label="Days away" value={m.days_away === null ? "not recorded" : String(m.days_away)} sub="since the last answer" />
          <StatTile
            label="Sessions per week"
            value={m.sessions_per_week.series.length ? fmt.one(m.sessions_per_week.series.reduce((a, p) => a + (p.value ?? 0), 0) / m.sessions_per_week.series.length) : "not recorded"}
            sub={`average, by ${m.sessions_per_week.basis}`}
          />
        </div>
      </Section>
      {!none && (
        <div className="grid gap-4 lg:grid-cols-2">
          <Section title="Accuracy by day">
            <LineChart series={[{ id: "a", name: "Right", points: dayPoints(m.accuracy_by_day) }]} format={fmt.pct} yMin={0} yMax={1} />
          </Section>
          <Section title="Answers by day">
            <LineChart series={[{ id: "n", name: "Answers", points: dayPoints(m.answers_by_day) }]} format={fmt.int} />
          </Section>
          <Section title="Hour of day">{m.hours.length ? <ColumnChart bins={hourBins(m.hours)} labelEvery={3} /> : <Empty>Hours not recorded.</Empty>}</Section>
          <Section title="Sessions per week" hint={`Counted by ${m.sessions_per_week.basis}.`}>
            <LineChart series={[{ id: "s", name: "Sessions", points: dayPoints(m.sessions_per_week.series) }]} xLabel="Week" format={fmt.one} />
          </Section>
        </div>
      )}
    </div>
  )
}

export function StudentView() {
  const { sid } = useParams<{ sid: string }>()
  const router = useRouter()
  const sp = useSearchParams()
  const t = sp.get("tab")
  const tab = (TABS as readonly string[]).includes(t ?? "") ? (t as string) : "journey"
  const j = useApi<Journey>(`admin/journey/${sid}`)
  const dg = useApi<Digest>(`admin/digest/student/${sid}`)
  const setTab = (v: string) => router.replace(`/admin/students/${sid}?tab=${v}`, { scroll: false })

  if (j.error) return <ErrorState error={j.error} onRetry={j.reload} />
  if (!j.data) return <Loading step={`Opening the journey of ${sid}…`} />
  const d = j.data
  return (
    <>
      <Button nativeButton={false} variant="ghost" size="sm" className="self-start" render={<Link href="/admin/students" />}>
        <ArrowLeftIcon data-icon="inline-start" />
        All students
      </Button>
      <PageHead title={d.student} line={d.label} tag={d.tag}>
        <p className="text-sm tabular-nums">
          {dayLabel(d.day)} · plan version {d.version} · goal: {d.goal}{" "}
          <Tip text="Day is the student's own clock. The plan version goes up each time the plan changes." />
        </p>
      </PageHead>
      {dg.data ? <DigestCard digest={dg.data} sid={sid} title="This student in a few lines" /> : dg.error ? null : <Loading step="Writing the summary…" rows={1} />}
      <Tabs value={tab} onValueChange={(v) => setTab(String(v))}>
        <TabsList className="max-w-full overflow-x-auto">
          <TabsTrigger value="journey">Journey</TabsTrigger>
          <TabsTrigger value="onboarding">Onboarding</TabsTrigger>
          <TabsTrigger value="behaviour">Behaviour</TabsTrigger>
          <TabsTrigger value="turns">Turns</TabsTrigger>
          <TabsTrigger value="edit">Edit</TabsTrigger>
        </TabsList>
        <TabsContent value="journey">
          <Journey_ sid={sid} j={d} />
        </TabsContent>
        <TabsContent value="onboarding">
          <OnboardingTab j={d} />
        </TabsContent>
        <TabsContent value="behaviour">
          <BehaviourTab sid={sid} synthetic={d.synthetic} />
        </TabsContent>
        <TabsContent value="turns">
          <TurnsTab sid={sid} />
        </TabsContent>
        <TabsContent value="edit">
          <EditTab
            sid={sid}
            j={d}
            onChanged={() => {
              refreshAll()
            }}
          />
        </TabsContent>
      </Tabs>
    </>
  )
}
