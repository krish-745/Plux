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
import { Checkbox } from "@/components/ui/checkbox"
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
import {
  Field,
  FieldContent,
  FieldDescription,
  FieldGroup,
  FieldLabel,
  FieldLegend,
  FieldSet,
  FieldTitle,
} from "@/components/ui/field"
import { Input } from "@/components/ui/input"
import { Progress } from "@/components/ui/progress"
import { RadioGroup, RadioGroupItem } from "@/components/ui/radio-group"
import { Spinner } from "@/components/ui/spinner"
import { Textarea } from "@/components/ui/textarea"
import { ToggleGroup, ToggleGroupItem } from "@/components/ui/toggle-group"
import { ChangeCard } from "@/components/funda/change-card"
import { ErrorState, Loading } from "@/components/funda/states"
import { useDockContext, useStudent } from "@/components/funda/student-context"
import { post, type BlockDetail, type Question, type Result, type SubmitOut } from "@/lib/api"
import { refreshAll, useApi } from "@/lib/use-api"
import { cn } from "@/lib/utils"

type Draft = { response?: number | number[] | string; hints: string[]; seconds: number; shown?: Result }
const LETTERS = "ABCDEFGH"
const FORMAT_WORDS: Record<string, string> = {
  mcq: "Pick one",
  msq: "Pick every one that's right",
  numeric: "Type a number",
}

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
            Answer keys in this build haven&apos;t all been checked by a person. Your report goes to the admin list.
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
                await post(`items/${q.item_id}/flag`, { student_id: sid, reason, note })
                toast.success("Thanks. It's on the admin list.")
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

function Reveal({ r }: { r: Result }) {
  return (
    <div className="flex flex-col gap-2 rounded-lg bg-muted p-3 text-sm">
      {r.answer && (
        <p>
          <span className="font-medium">Answer: </span>
          {r.answer}
        </p>
      )}
      {r.solution && <p className="whitespace-pre-line text-muted-foreground">{r.solution}</p>}
      {!r.answer && !r.solution && <p className="text-muted-foreground">No worked answer is stored for this one.</p>}
    </div>
  )
}

function AnswerControl({
  q,
  value,
  onChange,
  disabled,
}: {
  q: Question
  value: Draft["response"]
  onChange: (v: Draft["response"]) => void
  disabled: boolean
}) {
  const opts = q.options ?? []
  if (q.format === "mcq" && opts.length) {
    return (
      <FieldSet>
        <FieldLegend variant="label">{FORMAT_WORDS.mcq}</FieldLegend>
        <RadioGroup
          value={typeof value === "number" ? String(value) : ""}
          onValueChange={(v) => onChange(Number(v))}
          disabled={disabled}
        >
          {opts.map((o, i) => (
            <FieldLabel key={i} htmlFor={`${q.item_id}-o${i}`}>
              <Field orientation="horizontal">
                <RadioGroupItem value={String(i)} id={`${q.item_id}-o${i}`} />
                <FieldContent>
                  <FieldTitle className="font-normal">
                    <span className="font-medium text-muted-foreground">{LETTERS[i]}.</span> {o}
                  </FieldTitle>
                </FieldContent>
              </Field>
            </FieldLabel>
          ))}
        </RadioGroup>
      </FieldSet>
    )
  }
  if (q.format === "msq" && opts.length) {
    const sel = Array.isArray(value) ? value : []
    return (
      <FieldSet>
        <FieldLegend variant="label">{FORMAT_WORDS.msq}</FieldLegend>
        <FieldGroup data-slot="checkbox-group" className="gap-3">
          {opts.map((o, i) => (
            <FieldLabel key={i} htmlFor={`${q.item_id}-c${i}`}>
              <Field orientation="horizontal">
                <Checkbox
                  id={`${q.item_id}-c${i}`}
                  checked={sel.includes(i)}
                  disabled={disabled}
                  onCheckedChange={(c) => onChange(c ? [...sel, i].sort() : sel.filter((x) => x !== i))}
                />
                <FieldContent>
                  <FieldTitle className="font-normal">
                    <span className="font-medium text-muted-foreground">{LETTERS[i]}.</span> {o}
                  </FieldTitle>
                </FieldContent>
              </Field>
            </FieldLabel>
          ))}
        </FieldGroup>
      </FieldSet>
    )
  }
  if (q.format === "numeric") {
    return (
      <Field>
        <FieldLabel htmlFor={`${q.item_id}-n`}>{FORMAT_WORDS.numeric}</FieldLabel>
        <Input
          id={`${q.item_id}-n`}
          inputMode="decimal"
          className="num max-w-xs"
          value={typeof value === "string" ? value : ""}
          onChange={(e) => onChange(e.target.value)}
          disabled={disabled}
          autoComplete="off"
        />
        <FieldDescription>Units are fine to include. Close answers count, within the key&apos;s precision.</FieldDescription>
      </Field>
    )
  }
  return (
    <Field>
      <FieldLabel htmlFor={`${q.item_id}-t`}>Your answer</FieldLabel>
      <Textarea
        id={`${q.item_id}-t`}
        value={typeof value === "string" ? value : ""}
        onChange={(e) => onChange(e.target.value)}
        disabled={disabled}
        rows={4}
      />
      <FieldDescription>
        The app can&apos;t grade written answers yet, so this one won&apos;t count as evidence. Write it out, then
        compare with the worked answer.
      </FieldDescription>
    </Field>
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
        <h1 className="text-3xl font-semibold">
          {graded.length ? (
            <span className="num">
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
          const word = r.correct === true ? "Right" : r.correct === false ? "Not this time" : r.shown ? "Shown" : "Not graded"
          return (
            <li key={r.item_id}>
              <Card size="sm">
                <CardHeader>
                  <CardDescription className="num">Question {i + 1}</CardDescription>
                  <CardTitle className="text-sm font-normal">{q?.text}</CardTitle>
                  <CardAction>
                    <Badge variant={r.correct === true ? "default" : r.correct === false ? "destructive" : "outline"}>
                      <Icon data-icon="inline-start" />
                      {word}
                    </Badge>
                  </CardAction>
                </CardHeader>
                <CardContent>
                  <Reveal r={r} />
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

  const open = React.useMemo(() => (data?.questions ?? []).filter((q) => !q.done), [data])
  const q = open[idx]
  useDockContext({ screen: "practise", topic, item_id: q?.item_id })

  React.useEffect(() => {
    started.current = Date.now()
  }, [idx])

  function patch(id: string, p: Partial<Draft>) {
    setDrafts((d) => ({ ...d, [id]: { ...(d[id] ?? { hints: [], seconds: 0 }), ...p } }))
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

  async function hint() {
    const rung = (d?.hints.length ?? 0) + 1
    if (rung > 3) return
    setBusy("hint")
    try {
      const r = await post<{ text: string }>(`items/${q.item_id}/hint`, { rung })
      patch(q.item_id, { hints: [...(d?.hints ?? []), r.text] })
    } catch (e) {
      toast.error((e as Error).message)
    } finally {
      setBusy(null)
    }
  }

  async function showMe() {
    setBusy("show")
    try {
      const r = await post<SubmitOut>(`students/${sid}/blocks/${topic}/answers`, {
        answers: [{ item_id: q.item_id, shown: true }],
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
      <div className="flex flex-col gap-3">
        <Button variant="ghost" size="sm" className="self-start" render={<Link href={`/s/${sid}`} />}>
          <ArrowLeftIcon data-icon="inline-start" />
          Today
        </Button>
        <div className="flex flex-wrap items-end justify-between gap-2">
          <div className="flex flex-col gap-1">
            <p className="text-sm text-muted-foreground">{data.reason_words}</p>
            <h1 className="text-2xl font-semibold sm:text-3xl">{data.topic_name}</h1>
          </div>
          <span className="num text-sm text-muted-foreground">
            {doneCount} of {open.length} answered
          </span>
        </div>
        <Progress value={(doneCount / open.length) * 100} aria-label="Questions answered" />
      </div>

      <Card key={q.item_id} className="animate-in fade-in-0 slide-in-from-bottom-1 duration-200">
        <CardHeader>
          <CardDescription className="num">
            Question {idx + 1} of {open.length}
          </CardDescription>
          <CardTitle className="text-base leading-relaxed font-normal whitespace-pre-line">
            {q.stem && <span className="mb-2 block text-muted-foreground">{q.stem}</span>}
            {q.text}
          </CardTitle>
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
                <li key={i} className="flex gap-2 rounded-lg border border-dashed p-3 text-sm">
                  <LightbulbIcon className="mt-0.5 size-4 shrink-0 text-proof-practising" aria-hidden />
                  <span>
                    <span className="font-medium">Hint {i + 1}. </span>
                    {h}
                  </span>
                </li>
              ))}
            </ol>
          )}

          {d?.shown && (
            <div className="flex flex-col gap-2">
              <p className="text-xs font-medium text-muted-foreground">Shown. This one won&apos;t count as evidence.</p>
              <Reveal r={d.shown} />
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
