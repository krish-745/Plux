"use client"

// The timed mock test (PS 2.4): one question per screen, a quiet timer, graded on the server as exam evidence.

import * as React from "react"
import Link from "next/link"
import { useParams } from "next/navigation"
import { ArrowLeftIcon, ArrowRightIcon, CircleCheckIcon, CircleXIcon, TimerIcon } from "lucide-react"

import { Badge } from "@/components/ui/badge"
import { Button } from "@/components/ui/button"
import { Card, CardContent, CardDescription, CardFooter, CardHeader, CardTitle } from "@/components/ui/card"
import { Progress } from "@/components/ui/progress"
import { AnswerControl, answered, type AnswerValue } from "@/components/funda/answer-control"
import { BuddySays } from "@/components/funda/buddy"
import { ProvenNow } from "@/components/funda/celebrate"
import { Earned } from "@/components/funda/progress-bits"
import { MathText } from "@/components/funda/math-text"
import { RichText } from "@/components/funda/rich-text"
import { ErrorState, Loading } from "@/components/funda/states"
import { post, type Points, type Question, type Readiness } from "@/lib/api"
import { refreshAll, useApi } from "@/lib/use-api"
import { cn } from "@/lib/utils"
import { useDockContext } from "@/components/funda/student-context"
import { focusMove, useScreenActions } from "@/lib/copilot/registry"

type MockQ = Question & { topic: string; topic_name: string }
type Mock = { minutes: number; questions: MockQ[]; ready: boolean; why: string | null; practised: number; needs: number }
type MockResult = {
  results: { item_id: string; topic: string; topic_name: string; correct: boolean; answer: string | null}[]
  right: number
  of: number
  minutes: number
  within_time: boolean
  skipped: number
  before: Readiness
  after: Readiness
  progress?: Points
  proven_now?: { id: string; name: string }[]
}

const mmss = (s: number) => `${Math.floor(Math.max(0, s) / 60)}:${String(Math.floor(Math.max(0, s) % 60)).padStart(2, "0")}`

export default function MockPage() {
  const { sid } = useParams<{ sid: string }>()
  const { data, error, reload } = useApi<Mock>(`students/${sid}/mock`)
  const [started, setStarted] = React.useState<number | null>(null)
  const [now, setNow] = React.useState(0)
  const [i, setI] = React.useState(0)
  const [ans, setAns] = React.useState<Record<string, AnswerValue>>({})
  const [secs, setSecs] = React.useState<Record<string, number>>({})
  const [shownAt, setShownAt] = React.useState(0)
  const [out, setOut] = React.useState<MockResult | null>(null)
  const [busy, setBusy] = React.useState(false)
  // Part 9 §9.3: focus only. No move between mock questions, and nothing revealed during a mock.
  useDockContext({ screen: "mock" })
  useScreenActions([focusMove("mock", "Highlight the question or the timer")])

  React.useEffect(() => {
    if (started === null || out) return
    const t = setInterval(() => setNow(Date.now()), 1000)
    return () => clearInterval(t)
  }, [started, out])

  if (error) return <ErrorState error={error} onRetry={reload} />
  if (!data) return <Loading step="Picking one fresh question from each of this week's topics" />

  const qs = data.questions
  const total = data.minutes * 60
  const elapsed = started ? (now - started) / 1000 : 0
  const left = total - elapsed

  function leave(k: number) {
    const q = qs[i]
    const spent = (Date.now() - shownAt) / 1000
    setSecs((s) => ({ ...s, [q.item_id]: (s[q.item_id] ?? 0) + spent }))
    setShownAt(Date.now())
    setI(k)
  }

  async function finish() {
    const q = qs[i]
    const s = { ...secs, [q.item_id]: (secs[q.item_id] ?? 0) + (Date.now() - shownAt) / 1000 }
    setBusy(true)
    try {
      const r = await post<MockResult>(`students/${sid}/mock/answers`, {
        answers: qs.map((x) => ({ item_id: x.item_id, response: ans[x.item_id] ?? null, seconds: Math.round(s[x.item_id] ?? 0) })),
        seconds: Math.round((Date.now() - (started ?? Date.now())) / 1000),
      })
      setOut(r)
      refreshAll()
    } finally {
      setBusy(false)
    }
  }

  if (!data.ready)
    return (
      <div className="mx-auto flex max-w-xl flex-col gap-6 py-6">
        <BuddySays mood="think">
          {data.why} A mock tests what you&apos;ve practised, so it unlocks once there&apos;s something to test.
        </BuddySays>
        <div className="flex flex-col gap-2">
          <Progress value={(Math.min(data.practised, data.needs) / data.needs) * 100} aria-label="Topics practised" />
          <p className="text-sm text-muted-foreground">
            <span className="font-mono text-foreground">
              {Math.min(data.practised, data.needs)}/{data.needs}
            </span>{" "}
            topics practised
          </p>
        </div>
        <Button nativeButton={false} render={<Link href={`/s/${sid}`} />} className="self-start">
          Practise a topic <ArrowRightIcon />
        </Button>
      </div>
    )

  if (out) {
    const gain = Math.round((out.after.proven_share - out.before.proven_share) * 100)
    return (
      <div className="mx-auto flex max-w-2xl flex-col gap-6 py-6">
        <ProvenNow topics={out.proven_now ?? []} />
        <BuddySays mood={out.right / out.of >= 0.6 ? "cheer" : "happy"}>
          {out.right === out.of
            ? `${out.of} of ${out.of} right in ${out.minutes} min. Counts as exam proof.`
            : `${out.right} of ${out.of} right in ${out.minutes} min. Exam answers weigh extra, so the plan now knows where to aim.`}
        </BuddySays>
        <div className="grid grid-cols-3 divide-x overflow-hidden rounded-md border bg-card">
          <Stat label="Right" value={`${out.right}/${out.of}`} />
          <Stat
            label="Time"
            value={`${out.minutes} min`}
            sub={out.within_time ? "inside the limit, counts as exam proof" : "over the limit, counts as practice"}
          />
          <Stat label="Proven" value={`${out.after.proven}`} sub={gain > 0 ? `+${gain}% toward your goal` : "topics, toward your goal"} />
        </div>
        {out.progress && <Earned p={out.progress} />}
        {out.skipped > 0 && (
          <p className="text-sm text-muted-foreground">
            {out.skipped} skipped. Skipped questions aren&apos;t counted either way.
          </p>
        )}
        <Card>
          <CardHeader>
            <CardTitle className="text-base">Question by question</CardTitle>
          </CardHeader>
          <CardContent className="flex flex-col">
            {out.results.map((r) => (
              <div key={r.item_id} className="flex min-h-10 items-start gap-2.5 border-b py-2 last:border-b-0">
                <span className={cn("mt-0.5 shrink-0", r.correct ? "text-proof-proven" : "text-proof-retry")}>
                  {r.correct ? (
                    <CircleCheckIcon className="size-4" strokeWidth={1.5} aria-hidden />
                  ) : (
                    <CircleXIcon className="size-4" strokeWidth={1.5} aria-hidden />
                  )}
                </span>
                <div className="min-w-0 flex-1 text-sm">
                  <p className="font-medium">{r.topic_name}</p>
                  {!r.correct && r.answer && (
                    <p className="text-muted-foreground">
                      Answer: <MathText text={r.answer} />
                    </p>
                  )}
                </div>
                <span className={cn("shrink-0 text-xs", r.correct ? "text-proof-proven" : "text-muted-foreground")}>
                  {r.correct ? "Right" : "Missed"}
                </span>
              </div>
            ))}
          </CardContent>
        </Card>
        <Button nativeButton={false} render={<Link href={`/s/${sid}`} />} className="self-start">
          See your new plan <ArrowRightIcon />
        </Button>
      </div>
    )
  }

  if (started === null)
    return (
      <div className="mx-auto flex max-w-xl flex-col gap-6 py-6">
        <BuddySays mood="wave">
          Practice exam: {qs.length} questions from this week&apos;s topics, {data.minutes} min. No hints. It weighs extra toward
          what you&apos;ve proven.
        </BuddySays>
        <div className="flex flex-wrap gap-2">
          {[...new Set(qs.map((q) => q.topic_name))].map((t) => (
            <Badge key={t} variant="outline">
              {t}
            </Badge>
          ))}
        </div>
        <Button
          size="lg"
          className="self-start"
          onClick={() => {
            setStarted(Date.now())
            setNow(Date.now())
            setShownAt(Date.now())
          }}
        >
          <TimerIcon /> Start the {data.minutes}-minute test
        </Button>
      </div>
    )

  const q = qs[i]
  const done = qs.filter((x) => answered(x.format, ans[x.item_id])).length
  return (
    <div className="mx-auto flex max-w-2xl flex-col gap-5 py-4">
      <div className="flex items-center gap-3">
        <Progress value={((i + 1) / qs.length) * 100} className="flex-1" aria-label={`Question ${i + 1} of ${qs.length}`} />
        <span
          className={cn("flex items-center gap-1 text-sm tabular-nums", left < 120 ? "text-[var(--proof-review)]" : "text-muted-foreground")}
          data-ai-id="mock.timer"
          role="timer"
          aria-label={`${mmss(left)} left`}
        >
          <TimerIcon className="size-4" strokeWidth={1.5} aria-hidden /> {mmss(left)}
        </span>
      </div>
      <Card key={q.item_id} className="motion-safe:animate-in motion-safe:fade-in motion-safe:slide-in-from-right-2" data-ai-id="mock.question">
        <CardHeader>
          <CardDescription>
            <span className="font-mono text-xs">
              Q{i + 1} of {qs.length}
            </span>{" "}
            · {q.topic_name}
          </CardDescription>
          <CardTitle className="text-base font-normal leading-relaxed">
            {q.stem && <RichText text={q.stem} className="mb-2 block text-muted-foreground" />}
            <RichText text={q.text} />
          </CardTitle>
        </CardHeader>
        <CardContent>
          <AnswerControl q={q} value={ans[q.item_id]} onChange={(v) => setAns((a) => ({ ...a, [q.item_id]: v }))} disabled={busy} />
        </CardContent>
        <CardFooter className="justify-between gap-2">
          <Button variant="ghost" disabled={i === 0} onClick={() => leave(i - 1)}>
            <ArrowLeftIcon /> Back
          </Button>
          {i < qs.length - 1 ? (
            <Button onClick={() => leave(i + 1)}>
              {answered(q.format, ans[q.item_id]) ? "Next" : "Skip"} <ArrowRightIcon />
            </Button>
          ) : (
            <Button onClick={finish} disabled={busy}>
              {busy ? "Grading…" : `Finish (${done} of ${qs.length} answered)`}
            </Button>
          )}
        </CardFooter>
      </Card>
      {left <= 0 && (
        <BuddySays mood="think">Time&apos;s up. Finish when you&apos;re ready; the real time is recorded.</BuddySays>
      )}
    </div>
  )
}

function Stat({ label, value, sub }: { label: string; value: string; sub?: string }) {
  return (
    <div className="px-3 py-2.5">
      <p className="text-xs text-muted-foreground">{label}</p>
      <p className="font-mono text-xl font-semibold">{value}</p>
      {sub && <p className="text-xs text-muted-foreground">{sub}</p>}
    </div>
  )
}
