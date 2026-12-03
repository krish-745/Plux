"use client"

import * as React from "react"
import Link from "next/link"
import { useParams } from "next/navigation"
import {
  ArrowLeftIcon,
  ArrowRightIcon,
  CheckIcon,
  EyeIcon,
  FlagIcon,
  LightbulbIcon,
  MinusCircleIcon,
  XIcon,
} from "lucide-react"
import { toast } from "sonner"

import { Alert, AlertDescription, AlertTitle } from "@/components/ui/alert"
import { Badge } from "@/components/ui/badge"
import { Button } from "@/components/ui/button"
import { Card, CardAction, CardContent, CardDescription, CardFooter, CardHeader, CardTitle } from "@/components/ui/card"
import {
  Dialog,
  DialogClose,
  DialogContent,
  DialogDescription,
  DialogFooter,
  DialogHeader,
  DialogTitle,
  DialogTrigger,
} from "@/components/ui/dialog"
import { Empty, EmptyContent, EmptyDescription, EmptyHeader, EmptyTitle } from "@/components/ui/empty"
import { Field, FieldGroup, FieldLabel } from "@/components/ui/field"
import { Progress } from "@/components/ui/progress"
import { Spinner } from "@/components/ui/spinner"
import { Textarea } from "@/components/ui/textarea"
import { ToggleGroup, ToggleGroupItem } from "@/components/ui/toggle-group"
import { AnswerControl } from "@/components/funda/answer-control"
import { Earned } from "@/components/funda/progress-bits"
import { BuddySays, finishLine } from "@/components/funda/buddy"
import { ProvenNow } from "@/components/funda/celebrate"
import { ChangeCard } from "@/components/funda/change-card"
import { PastPapers } from "@/components/funda/past-papers"
import { SourceChips, SourceDialog } from "@/components/funda/source-chip"
import { focusMove, useScreenActions } from "@/lib/copilot/registry"
import { MathText } from "@/components/funda/math-text"
import { RichText } from "@/components/funda/rich-text"
import { ErrorState, Loading } from "@/components/funda/states"
import { useDockContext, useStudent } from "@/components/funda/student-context"
import { COPY } from "@/lib/copy"
import { post, type BlockDetail,
  type Source, type Question, type Result, type SubmitOut } from "@/lib/api"
import { refreshAll, useApi } from "@/lib/use-api"
import { cn } from "@/lib/utils"

type Draft = { response?: number | number[] | string; hints: string[]; seconds: number; shown?: Result }

function answered(q: Question, d?: Draft) {
  if (!d) return false
  if (d.shown) return true
  const r = d.response
  if (q.format === "msq") return Array.isArray(r) && r.length > 0
  if (q.format === "numeric") return typeof r === "string" && r.trim() !== ""
  if (q.format === "mcq") return typeof r === "number"
  return typeof r === "string" && r.trim() !== ""
}

function FlagDialog({ q, sid }: { q: Question; sid: string }) {
  const [reason, setReason] = React.useState("wrong_answer")
  const [note, setNote] = React.useState("")
  const [open, setOpen] = React.useState(false)
  return (
    <Dialog open={open} onOpenChange={setOpen}>
      <DialogTrigger render={<Button variant="ghost" size="sm" />}>
        <FlagIcon data-icon="inline-start" />
        Report a problem
      </DialogTrigger>
      <DialogContent>
        <DialogHeader>
          <DialogTitle>What&apos;s wrong with this question?</DialogTitle>
          <DialogDescription>
            Answer keys in this build haven&apos;t all been checked by a person. If this is a practice question, it won&apos;t count for you, right or wrong, until we&apos;ve looked.
          </DialogDescription>
        </DialogHeader>
        <FieldGroup>
          <Field>
            <FieldLabel id="flag-reason">Problem</FieldLabel>
            <ToggleGroup
              aria-labelledby="flag-reason"
              variant="outline"
              value={[reason]}
              onValueChange={(v) => v[0] && setReason(v[0])}
              className="flex-wrap"
            >
              <ToggleGroupItem value="wrong_answer">Answer looks wrong</ToggleGroupItem>
              <ToggleGroupItem value="unclear">Unclear</ToggleGroupItem>
              <ToggleGroupItem value="off_topic">Wrong topic</ToggleGroupItem>
              <ToggleGroupItem value="other">Other</ToggleGroupItem>
            </ToggleGroup>
          </Field>
          <Field>
            <FieldLabel htmlFor="flag-note">Anything to add (optional)</FieldLabel>
            <Textarea id="flag-note" value={note} onChange={(e) => setNote(e.target.value)} maxLength={500} />
          </Field>
        </FieldGroup>
        <DialogFooter>
          <DialogClose render={<Button variant="outline" />}>Cancel</DialogClose>
          <Button
            onClick={async () => {
              try {
                const r = await post<{ message?: string }>(`items/${q.item_id}/flag`, { student_id: sid, reason, note })
                toast.success(r.message ?? "Thanks. It's on the review list.")
                setOpen(false)
              } catch (e) {
                toast.error((e as Error).message)
              }
            }}
          >
            Send report
          </Button>
        </DialogFooter>
      </DialogContent>
    </Dialog>
  )
}

function Reveal({ r, sources }: { r: Result; sources?: Source[] }) {
  return (
    <div className="flex flex-col gap-2 rounded-md border bg-muted/50 px-3 py-2.5 text-sm">
      <SourceChips sources={r.sources ?? sources} />
      {r.answer && (
        <p>
          <span className="font-medium">Answer: </span>
          <MathText text={r.answer} />
        </p>
      )}
      {r.solution && <RichText text={r.solution} className="block text-muted-foreground" />}
      {!r.answer && !r.solution && <p className="text-muted-foreground">No worked answer is stored for this one.</p>}
    </div>
  )
}

function Results({
  sid,
  block,
  out,
}: {
  sid: string
  block: BlockDetail
  out: SubmitOut
}) {
  const byId = Object.fromEntries(block.questions.map((q) => [q.item_id, q]))
  const graded = out.results.filter((r) => r.correct !== null)
  const right = graded.filter((r) => r.correct).length
  return (
    <div className="flex flex-col gap-6">
      <header className="flex flex-col gap-1">
        <p className="text-sm text-muted-foreground">{block.topic_name}</p>
        <h1 className="text-2xl font-semibold tracking-tight">
          {graded.length ? (
            <span className="font-mono">
              {right} of {graded.length} right
            </span>
          ) : (
            "Nothing graded this time"
          )}
        </h1>
        <p className="text-sm text-muted-foreground">
          {out.recorded
            ? `${out.recorded} answer${out.recorded === 1 ? "" : "s"} recorded as evidence. Shown answers and written ones don't count.`
            : "No answers were recorded as evidence, so your plan stays as it was."}
        </p>
      </header>

      <ProvenNow topics={out.proven_now ?? []} />
      {(() => {
        const f = finishLine(right, graded.length, out.progress?.earned ?? 0)
        return <BuddySays mood={f.mood}>{f.text}</BuddySays>
      })()}
      {out.progress && <Earned p={out.progress} />}

      {out.moved && (
        <div className="rounded-md border px-3 py-2.5 text-sm" role="status">
          <p className="num font-medium">{out.moved.words}</p>
          {out.moved.note && <p className="mt-1 text-xs text-muted-foreground">{out.moved.note}</p>}
        </div>
      )}

      {out.change ? (
        <ChangeCard change={out.change} />
      ) : out.recorded > 0 ? (
        <Alert>
          <CheckIcon />
          <AlertTitle>Your plan held</AlertTitle>
          <AlertDescription>
            The engine re-planned on these answers and kept the same plan (version {out.version}). It moves when the
            evidence says it should.
          </AlertDescription>
        </Alert>
      ) : null}

      <ol className="flex flex-col gap-3">
        {out.results.map((r, i) => {
          const q = byId[r.item_id]
          const Icon = r.correct === true ? CheckIcon : r.correct === false ? XIcon : MinusCircleIcon
          const word = r.held ? COPY.flag.held : r.correct === true ? "Right" : r.correct === false ? "Not this time" : r.shown ? "Shown" : "Not graded"
          return (
            <li key={r.item_id}>
              <Card size="sm">
                <CardHeader>
                  <CardDescription className="font-mono text-xs">Q{i + 1}</CardDescription>
                  <CardTitle className="text-sm font-normal">{q?.text}</CardTitle>
                  <CardAction>
                    <Badge
                      variant="outline"
                      className={cn(
                        r.correct === true && "text-proof-proven",
                        r.correct === false && "text-proof-retry",
                        r.correct === null && "text-muted-foreground"
                      )}
                    >
                      <Icon data-icon="inline-start" />
                      {word}
                    </Badge>
                  </CardAction>
                </CardHeader>
                <CardContent>
                  <Reveal r={r} sources={q?.sources} />
                </CardContent>
              </Card>
            </li>
          )
        })}
      </ol>

      <div className="flex flex-wrap gap-2">
        <Button size="lg" render={<Link href={`/s/${sid}`} />}>
          Back to today
          <ArrowRightIcon data-icon="inline-end" />
        </Button>
        <Button size="lg" variant="outline" render={<Link href={`/s/${sid}/you`} />}>
          See what you know
        </Button>
      </div>
    </div>
  )
}

export default function PractisePage() {
  const { sid, ask } = useStudent()
  const { topic } = useParams<{ topic: string }>()
  const { data, error, loading, reload } = useApi<BlockDetail>(`students/${sid}/blocks/${topic}`)
  const [idx, setIdx] = React.useState(0)
  const [drafts, setDrafts] = React.useState<Record<string, Draft>>({})
  const [busy, setBusy] = React.useState<null | "hint" | "show" | "submit">(null)
  const [out, setOut] = React.useState<SubmitOut | null>(null)
  const started = React.useRef<number>(0) // set when each question shows
  const session = React.useRef("") // p1.1 C2: one id per visit, made in the effect (render stays pure); the server logs it
  React.useEffect(() => {
    if (!session.current) session.current = `s${Date.now().toString(36)}${Math.random().toString(36).slice(2, 10)}`
    // Part 2: the session opens (or resumes) this topic's board thread; its events become short notes there
    post(`students/${sid}/sessions`, { session: session.current, topic }).catch(() => {})
  }, [sid, topic])

  const open = React.useMemo(() => (data?.questions ?? []).filter((q) => !q.done), [data])
  const q = open[idx]
  useDockContext({
    screen: "practise",
    topic,
    item_id: q?.item_id,
    step: q ? { n: idx + 1, of: open.length } : undefined,
  })

  React.useEffect(() => {
    started.current = Date.now()
  }, [idx])

  // Part 9 §9.3: the next hint in the existing order (never the answer), a passage's source, and focus
  const [shownSource, setShownSource] = React.useState<Source | null>(null)
  const canHint = !!q && !drafts[q.item_id]?.shown && (drafts[q.item_id]?.hints.length ?? 0) < 3 && busy === null && !out
  useScreenActions([
    ...(canHint ? [{ type: "show_hint", describe: "Show the next hint, never the answer", run: () => void requestHint() }] : []),
    {
      type: "open_source",
      describe: "Show where a passage from your notes comes from",
      args: { passage: ["N1", "N2", "N3", "N4"] },
      run: (_args: Record<string, string>, a?: { source?: unknown }) => {
        if (a?.source) setShownSource(a.source as Source)
      },
    },
    focusMove("practise", "Highlight the question or where it comes from"),
  ])

  function patch(id: string, p: Partial<Draft>) {
    setDrafts((d) => ({ ...d, [id]: { ...(d[id] ?? { hints: [], seconds: 0 }), ...p } }))
  }

  async function requestHint() {
    if (!q) return
    const d = drafts[q.item_id]
    const rung = (d?.hints.length ?? 0) + 1
    if (rung > 3) return
    setBusy("hint")
    try {
      const r = await post<{ text: string }>(`items/${q.item_id}/hint`, { rung, student_id: sid, session: session.current })
      patch(q.item_id, { hints: [...(d?.hints ?? []), r.text] })
    } catch (e) {
      toast.error((e as Error).message)
    } finally {
      setBusy(null)
    }
  }

  function leave(nextIdx: number) {
    if (q) {
      const spent = (Date.now() - started.current) / 1000
      patch(q.item_id, { seconds: (drafts[q.item_id]?.seconds ?? 0) + spent })
    }
    setIdx(nextIdx)
  }

  if (error) return <ErrorState error={error} onRetry={reload} />
  if (loading && !data) return <Loading step="Fetching this topic's questions…" />
  if (!data) return null
  if (out)
    return (
      <div className="mx-auto max-w-3xl">
        <Results sid={sid} block={data} out={out} />
      </div>
    )

  if (!open.length) {
    return (
      <Empty className="border">
        <EmptyHeader>
          <EmptyTitle>{data.questions.length ? "You've answered these this week" : "No questions on file yet"}</EmptyTitle>
          <EmptyDescription>
            {data.questions.length
              ? `${data.topic_name} is done for this week. The engine may ask again later, to check it stuck.`
              : `${data.topic_name} has reading but no questions in the graph so far.`}
          </EmptyDescription>
        </EmptyHeader>
        <EmptyContent>
          <Button render={<Link href={`/s/${sid}`} />}>Back to today</Button>
        </EmptyContent>
      </Empty>
    )
  }

  const d = drafts[q.item_id]
  const isLast = idx === open.length - 1
  const doneCount = open.filter((x) => answered(x, drafts[x.item_id])).length

  const hint = requestHint

  async function showMe() {
    setBusy("show")
    try {
      const r = await post<SubmitOut>(`students/${sid}/blocks/${topic}/answers`, {
        answers: [{ item_id: q.item_id, shown: true, session: session.current }],
      })
      patch(q.item_id, { shown: r.results[0] })
    } catch (e) {
      toast.error((e as Error).message)
    } finally {
      setBusy(null)
    }
  }

  async function submit() {
    const spent = (Date.now() - started.current) / 1000
    const all = { ...drafts, [q.item_id]: { ...(drafts[q.item_id] ?? { hints: [] }), seconds: (d?.seconds ?? 0) + spent } }
    const answers = open
      .filter((x) => answered(x, all[x.item_id]) && !all[x.item_id]?.shown)
      .map((x) => {
        const a = all[x.item_id]
        return {
          item_id: x.item_id,
          response: a.response,
          seconds: Math.round(a.seconds),
          hints: Math.min(3, a.hints.length),
          session: session.current,
        }
      })
    const shownResults = open.filter((x) => all[x.item_id]?.shown).map((x) => all[x.item_id].shown as Result)
    if (!answers.length && !shownResults.length) {
      toast.message("Answer at least one question first.")
      return
    }
    setBusy("submit")
    try {
      const r = answers.length
        ? await post<SubmitOut>(`students/${sid}/blocks/${topic}/answers`, { answers })
        : { results: [], recorded: 0, changed: false, version: 0, triggers: [], invalid: null, change: null }
      const order = open.map((x) => x.item_id)
      const results = [...r.results, ...shownResults].sort((a, b) => order.indexOf(a.item_id) - order.indexOf(b.item_id))
      setOut({ ...r, results })
      refreshAll()
      window.scrollTo({ top: 0 })
    } catch (e) {
      toast.error((e as Error).message)
    } finally {
      setBusy(null)
    }
  }

  return (
    <div className="mx-auto flex max-w-3xl flex-col gap-6">
      <SourceDialog source={shownSource} onClose={() => setShownSource(null)} />
      <div className="flex flex-col gap-3">
        <Button variant="ghost" size="sm" className="self-start" render={<Link href={`/s/${sid}`} />}>
          <ArrowLeftIcon data-icon="inline-start" />
          Today
        </Button>
        <div className="flex flex-wrap items-end justify-between gap-2">
          <div className="flex flex-col gap-1">
            <p className="text-sm text-muted-foreground">{data.reason_words}</p>
            <h1 className="text-xl font-semibold tracking-tight sm:text-2xl">{data.topic_name}</h1>
          </div>
          <span className="text-sm text-muted-foreground">
            <span className="font-mono text-foreground">{doneCount}/{open.length}</span> answered
          </span>
        </div>
        <Progress value={(doneCount / open.length) * 100} aria-label="Questions answered" />
        <PastPapers sid={sid} topic={topic} />
      </div>

      <Card key={q.item_id} className="animate-in fade-in-0 slide-in-from-bottom-1 duration-200" data-ai-id="practise.question">
        <CardHeader>
          <CardDescription className="font-mono text-xs">
            Q{idx + 1} of {open.length}
          </CardDescription>
          <CardTitle className="text-base leading-relaxed font-normal whitespace-pre-line">
            {q.stem && <RichText text={q.stem} className="mb-2 block text-muted-foreground" />}
            <RichText text={q.text} />
          </CardTitle>
          {!!q.sources?.length && (
            <div data-ai-id="practise.sources" className="mt-2 self-start">
              <SourceChips sources={q.sources} />
            </div>
          )}
          <CardAction className="flex flex-col items-end gap-1">
            <Badge variant="outline">{q.source === "pyq" ? "Past paper" : "Practice question"}</Badge>
          </CardAction>
        </CardHeader>
        <CardContent className="flex flex-col gap-4">
          <AnswerControl
            q={q}
            value={d?.response}
            onChange={(v) => patch(q.item_id, { response: v })}
            disabled={!!d?.shown}
          />

          {!!d?.hints.length && (
            <ol className="flex flex-col gap-2" aria-label="Hints">
              {d.hints.map((h, i) => (
                <li key={i} className="flex gap-2 rounded-md border border-dashed px-3 py-2.5 text-sm">
                  <LightbulbIcon className="mt-0.5 size-4 shrink-0 text-proof-practising" aria-hidden />
                  <span>
                    <span className="font-mono text-xs text-muted-foreground">Hint {i + 1} </span>
                    {h}
                  </span>
                </li>
              ))}
            </ol>
          )}

          {d?.shown && (
            <div className="flex flex-col gap-2">
              <p className="text-xs font-medium text-muted-foreground">Shown. This one won&apos;t count as evidence.</p>
              <Reveal r={d.shown} sources={q.sources} />
            </div>
          )}
        </CardContent>
        <CardFooter className="flex flex-wrap items-center justify-between gap-2">
          <div className="flex flex-wrap gap-1">
            <Button
              variant="outline"
              size="sm"
              onClick={hint}
              disabled={busy !== null || !!d?.shown || (d?.hints.length ?? 0) >= 3}
            >
              {busy === "hint" ? <Spinner data-icon="inline-start" /> : <LightbulbIcon data-icon="inline-start" />}
              {(d?.hints.length ?? 0) === 0 ? "A hint" : (d?.hints.length ?? 0) >= 3 ? "No more hints" : "Another hint"}
            </Button>
            <Button variant="ghost" size="sm" onClick={showMe} disabled={busy !== null || !!d?.shown}>
              {busy === "show" ? <Spinner data-icon="inline-start" /> : <EyeIcon data-icon="inline-start" />}
              Just show me
            </Button>
            <Button variant="ghost" size="sm" onClick={() => ask(`Explain ${data.topic_name}`)}>
              Explain the idea
            </Button>
          </div>
          <FlagDialog q={q} sid={sid} />
        </CardFooter>
      </Card>

      {!q.gradable && q.format !== "short" && q.format !== "long" && (
        <p className="text-xs text-muted-foreground">
          This question&apos;s key has more than one part, so the app won&apos;t grade it. It won&apos;t count as
          evidence.
        </p>
      )}

      <div className="flex items-center justify-between gap-2">
        <Button variant="outline" onClick={() => leave(idx - 1)} disabled={idx === 0 || busy !== null}>
          <ArrowLeftIcon data-icon="inline-start" />
          Back
        </Button>
        <div className="flex gap-2">
          {!isLast && (
            <Button variant={answered(q, d) ? "default" : "outline"} onClick={() => leave(idx + 1)} disabled={busy !== null}>
              {answered(q, d) ? "Next" : "Skip for now"}
              <ArrowRightIcon data-icon="inline-end" />
            </Button>
          )}
          <Button
            onClick={submit}
            disabled={busy !== null || doneCount === 0}
            variant={isLast ? "default" : "secondary"}
            className={cn(!isLast && "hidden sm:inline-flex")}
          >
            {busy === "submit" ? <Spinner data-icon="inline-start" /> : <CheckIcon data-icon="inline-start" />}
            {busy === "submit" ? "Grading and re-planning…" : `Submit ${doneCount} answer${doneCount === 1 ? "" : "s"}`}
          </Button>
        </div>
      </div>
    </div>
  )
}
