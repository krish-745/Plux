"use client"

// A check from start_check (PRD v2 04c tool 3; prototype/api/checks.py): a few questions answered in one sitting, no
// keys in the browser, graded on the server once, then the results and any topic proven by it. Built on the mock
// test's pieces, without the timer.

import * as React from "react"
import Link from "next/link"
import { useParams } from "next/navigation"
import { ArrowLeftIcon, ArrowRightIcon, CheckIcon, MinusIcon, XIcon } from "lucide-react"

import { Badge } from "@/components/ui/badge"
import { Button } from "@/components/ui/button"
import { Card, CardContent, CardDescription, CardFooter, CardHeader, CardTitle } from "@/components/ui/card"
import { Progress } from "@/components/ui/progress"
import { AnswerControl, answered, type AnswerValue } from "@/components/funda/answer-control"
import { BuddySays } from "@/components/funda/buddy"
import { ProvenNow } from "@/components/funda/celebrate"
import { MathText } from "@/components/funda/math-text"
import { RichText } from "@/components/funda/rich-text"
import { ErrorState, Loading } from "@/components/funda/states"
import { useDockContext } from "@/components/funda/student-context"
import { post, type Question } from "@/lib/api"
import { refreshAll, useApi } from "@/lib/use-api"
import { TOOL_COPY } from "@/lib/tool-copy"
import { cn } from "@/lib/utils"

const C = TOOL_COPY.check

type CheckQ = Question
type Check = {
  check_id: string
  kind: string
  unit: string
  unit_name: string
  status: "open" | "answered" | string
  questions: CheckQ[]
}
type CheckResult = {
  check_id: string
  results: { item_id: string; correct: boolean | null; answer: string | null; solution: string | null }[]
  recorded: number
  changed: boolean
  proven_now: string[]
}

export default function CheckPage() {
  const { sid, cid } = useParams<{ sid: string; cid: string }>()
  const { data, error, reload } = useApi<Check>(`students/${sid}/checks/${cid}`)
  const [started, setStarted] = React.useState(false)
  const [i, setI] = React.useState(0)
  const [ans, setAns] = React.useState<Record<string, AnswerValue>>({})
  const [secs, setSecs] = React.useState<Record<string, number>>({})
  const [shownAt, setShownAt] = React.useState(0)
  const [out, setOut] = React.useState<CheckResult | null>(null)
  const [busy, setBusy] = React.useState(false)
  const [failed, setFailed] = React.useState<string | null>(null)
  const qs = data?.questions ?? []
  // Nothing is revealed during a check, so the dock only knows which topic and question are on screen.
  useDockContext({
    screen: "check",
    topic: data?.unit,
    item_id: started && !out ? qs[i]?.item_id : undefined,
    step: started && !out && qs.length ? { n: i + 1, of: qs.length } : undefined,
  })

  if (error) return <ErrorState error={error} onRetry={reload} />
  if (!data) return <Loading step={C.loading} />

  const back = (
    <Button nativeButton={false} render={<Link href={`/s/${sid}`} />} className="self-start">
      {C.done} <ArrowRightIcon />
    </Button>
  )

  if (data.status !== "open" && !out)
    return (
      <div className="mx-auto flex max-w-xl flex-col gap-6 py-6">
        <BuddySays mood="think" size={80}>{C.answeredAlready}</BuddySays>
        {back}
      </div>
    )
  if (!qs.length)
    return (
      <div className="mx-auto flex max-w-xl flex-col gap-6 py-6">
        <BuddySays mood="think" size={80}>{C.empty}</BuddySays>
        {back}
      </div>
    )

  function spentNow() {
    const q = qs[i]
    return { ...secs, [q.item_id]: (secs[q.item_id] ?? 0) + (Date.now() - shownAt) / 1000 }
  }

  function go(k: number) {
    setSecs(spentNow())
    setShownAt(Date.now())
    setI(k)
  }

  async function finish() {
    const s = spentNow()
    setBusy(true)
    setFailed(null)
    try {
      const r = await post<CheckResult>(`students/${sid}/checks/${cid}/answers`, {
        answers: qs.map((x) => ({ item_id: x.item_id, response: ans[x.item_id] ?? null, seconds: Math.round(s[x.item_id] ?? 0) })),
      })
      setOut(r)
      refreshAll()
    } catch (e) {
      setFailed((e as Error).message)
    } finally {
      setBusy(false)
    }
  }

  if (out) {
    const marked = out.results.filter((r) => r.correct !== null)
    const right = marked.filter((r) => r.correct).length
    const byId = new Map(qs.map((q, k) => [q.item_id, k]))
    return (
      <div className="mx-auto flex max-w-2xl flex-col gap-6 py-6">
        <ProvenNow topics={out.proven_now.map((id) => ({ id, name: id === data.unit ? data.unit_name : id }))} />
        <BuddySays mood={marked.length && right === marked.length ? "cheer" : "happy"} size={80}>
          {marked.length ? `${C.score(right, marked.length)} ` : ""}
          {C.counted(out.recorded)}
        </BuddySays>
        <Card>
          <CardHeader>
            <CardDescription>{C.kind[data.kind] ?? data.kind}</CardDescription>
            <CardTitle className="text-balance">{data.unit_name}</CardTitle>
          </CardHeader>
          <CardContent className="flex flex-col gap-2">
            {out.results.map((r) => {
              const k = byId.get(r.item_id) ?? 0
              return (
                <div key={r.item_id} className="flex items-start gap-3 rounded-xl border px-3 py-2">
                  <span
                    className={cn(
                      "mt-0.5 grid size-6 shrink-0 place-items-center rounded-full",
                      r.correct ? "bg-primary text-primary-foreground" : "bg-muted text-muted-foreground",
                    )}
                    aria-hidden
                  >
                    {r.correct === null ? <MinusIcon className="size-4" /> : r.correct ? <CheckIcon className="size-4" /> : <XIcon className="size-4" />}
                  </span>
                  <div className="min-w-0 text-sm">
                    <p className="font-semibold">
                      {C.of(k + 1, qs.length)}
                      <span className="sr-only">
                        {r.correct === null ? `, ${C.unmarked}` : r.correct ? ", right" : ", not right"}
                      </span>
                    </p>
                    {r.correct === null && <p className="text-muted-foreground">{C.unmarked}</p>}
                    {r.correct === false && r.answer && (
                      <p className="text-muted-foreground">
                        {C.answer}: <MathText text={r.answer} />
                      </p>
                    )}
                    {r.correct === false && r.solution && (
                      <details className="mt-1">
                        <summary className="cursor-pointer text-muted-foreground">{C.solution}</summary>
                        <RichText text={r.solution} className="mt-1 block text-pretty" />
                      </details>
                    )}
                  </div>
                </div>
              )
            })}
          </CardContent>
        </Card>
        {back}
      </div>
    )
  }

  if (!started)
    return (
      <div className="mx-auto flex max-w-xl flex-col gap-6 py-6">
        <Badge variant="secondary" className="self-start">{C.kind[data.kind] ?? data.kind}</Badge>
        <BuddySays mood="wave" size={80}>{C.intro(qs.length, data.unit_name)}</BuddySays>
        <Button
          size="lg"
          className="self-start"
          onClick={() => {
            setStarted(true)
            setShownAt(Date.now())
          }}
        >
          {C.start} <ArrowRightIcon />
        </Button>
      </div>
    )

  const q = qs[i]
  const done = qs.filter((x) => answered(x.format, ans[x.item_id])).length
  return (
    <div className="mx-auto flex max-w-2xl flex-col gap-5 py-4">
      <Progress value={((i + 1) / qs.length) * 100} aria-label={C.of(i + 1, qs.length)} />
      <Card key={q.item_id} className="motion-safe:animate-in motion-safe:fade-in motion-safe:slide-in-from-right-2">
        <CardHeader>
          <CardDescription className="tabular-nums">
            {C.of(i + 1, qs.length)} · {data.unit_name}
          </CardDescription>
          <CardTitle className="text-base font-semibold leading-relaxed">
            {q.stem && <RichText text={q.stem} className="mb-2 block text-muted-foreground" />}
            <RichText text={q.text} />
          </CardTitle>
        </CardHeader>
        <CardContent>
          <AnswerControl q={q} value={ans[q.item_id]} onChange={(v) => setAns((a) => ({ ...a, [q.item_id]: v }))} disabled={busy} />
        </CardContent>
        <CardFooter className="justify-between gap-2">
          <Button variant="ghost" disabled={i === 0 || busy} onClick={() => go(i - 1)}>
            <ArrowLeftIcon /> {C.back}
          </Button>
          {i < qs.length - 1 ? (
            <Button onClick={() => go(i + 1)}>
              {answered(q.format, ans[q.item_id]) ? C.next : C.skip} <ArrowRightIcon />
            </Button>
          ) : (
            <Button onClick={finish} disabled={busy}>
              {busy ? C.grading : C.finish(done, qs.length)}
            </Button>
          )}
        </CardFooter>
      </Card>
      {failed && (
        <p role="alert" className="text-sm text-destructive">
          {failed}
        </p>
      )}
    </div>
  )
}
