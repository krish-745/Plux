"use client"

import * as React from "react"
import { DatabaseIcon, SaveIcon, SearchIcon } from "lucide-react"
import { toast } from "sonner"

import { Badge } from "@/components/ui/badge"
import { Button } from "@/components/ui/button"
import { Checkbox } from "@/components/ui/checkbox"
import { Input } from "@/components/ui/input"
import { Label } from "@/components/ui/label"
import { Spinner } from "@/components/ui/spinner"
import { Textarea } from "@/components/ui/textarea"
import { ErrorState, Loading } from "@/components/funda/states"
import { EditOutcome, FieldError } from "@/components/admin/a-edit"
import {
  Empty,
  PageHead,
  Section,
  TableBox,
  th,
  td,
} from "@/components/admin/a-shared"
import {
  clock,
  type AuditRow,
  type EditResult,
  type Edits,
} from "@/lib/admin-a"
import { api } from "@/lib/api"
import { useApi } from "@/lib/use-api"

const errText = (e: unknown) =>
  e instanceof Error ? e.message : "Something went wrong."
type CourseHit = { code: string; name: string; credits: number | null }
type QuestionHit = { id: string; format: string; text: string }
type QuestionFull = {
  id: string
  format: string
  question_text: string
  answer: string | null
  options: unknown
  retired: boolean
}

function useSearch<T>(path: (q: string) => string, q: string) {
  const [hits, setHits] = React.useState<T[] | null>(null)
  React.useEffect(() => {
    if (q.trim().length < 2) return
    let live = true
    const t = setTimeout(() => {
      api<{ rows: T[] }>(path(q))
        .then((r) => live && setHits(r.rows))
        .catch(() => live && setHits([]))
    }, 250)
    return () => {
      live = false
      clearTimeout(t)
    }
  }, [q, path])
  return q.trim().length < 2 ? null : hits
}

const coursePath = (q: string) =>
  `admin/lookup/courses?q=${encodeURIComponent(q)}`
const questionPath = (q: string) =>
  `admin/lookup/questions?q=${encodeURIComponent(q)}`

function CourseEditor({ onSaved }: { onSaved: () => void }) {
  const [q, setQ] = React.useState("")
  const hits = useSearch<CourseHit>(coursePath, q)
  const [pick, setPick] = React.useState<CourseHit | null>(null)
  const [name, setName] = React.useState("")
  const [credits, setCredits] = React.useState("")
  const [busy, setBusy] = React.useState(false)
  const [err, setErr] = React.useState<string | null>(null)
  const [out, setOut] = React.useState<EditResult | null>(null)
  function choose(c: CourseHit) {
    setPick(c)
    setName(c.name)
    setCredits(c.credits === null ? "" : String(c.credits))
    setErr(null)
    setOut(null)
  }
  async function save() {
    if (!pick) return
    const body: Record<string, unknown> = {}
    if (name.trim() !== pick.name) body.name = name.trim()
    if (credits !== "" && Number(credits) !== pick.credits)
      body.credits = Number(credits)
    if (!Object.keys(body).length) return setErr("Nothing changed yet.")
    setBusy(true)
    setErr(null)
    try {
      const r = await api<EditResult>(
        `admin/edit/course/${encodeURIComponent(pick.code)}`,
        { method: "PATCH", body }
      )
      setOut(r)
      setPick({
        ...pick,
        name: name.trim(),
        credits: credits === "" ? pick.credits : Number(credits),
      })
      toast.success(r.message)
      onSaved()
    } catch (e) {
      setErr(errText(e))
    } finally {
      setBusy(false)
    }
  }
  return (
    <Section
      title="A course"
      hint="Name and credits. Every student who plans this course is re-planned."
    >
      <div className="relative flex max-w-md items-center">
        <SearchIcon
          className="pointer-events-none absolute left-2.5 size-4 text-muted-foreground"
          aria-hidden
        />
        <Input
          aria-label="Find a course"
          placeholder="Course code or name"
          className="pl-8"
          value={q}
          onChange={(e) => setQ(e.target.value)}
        />
      </div>
      {hits && !pick && (
        <ul className="flex max-h-60 flex-col overflow-y-auto rounded-lg border text-sm">
          {hits.length === 0 && (
            <li className="p-2 text-muted-foreground">No course matches.</li>
          )}
          {hits.map((c) => (
            <li key={c.code}>
              <button
                type="button"
                className="flex w-full gap-2 px-2.5 py-1.5 text-left hover:bg-muted"
                onClick={() => choose(c)}
              >
                <span className="font-mono text-xs">{c.code}</span>
                <span className="min-w-0 flex-1 truncate">{c.name}</span>
                <span className="text-xs text-muted-foreground tabular-nums">
                  {c.credits ?? "–"} cr
                </span>
              </button>
            </li>
          ))}
        </ul>
      )}
      {pick && (
        <div className="flex flex-col gap-3">
          <p className="flex items-center gap-2 text-sm">
            <span className="font-mono text-xs">{pick.code}</span>
            <Button size="sm" variant="ghost" onClick={() => setPick(null)}>
              Pick another
            </Button>
          </p>
          <div className="grid gap-3 sm:grid-cols-[1fr_8rem]">
            <div className="flex flex-col gap-1.5">
              <Label htmlFor="cname">Name</Label>
              <Input
                id="cname"
                value={name}
                onChange={(e) => setName(e.target.value)}
              />
            </div>
            <div className="flex flex-col gap-1.5">
              <Label htmlFor="ccred">Credits</Label>
              <Input
                id="ccred"
                inputMode="decimal"
                className="tabular-nums"
                value={credits}
                onChange={(e) => setCredits(e.target.value)}
              />
            </div>
          </div>
          <FieldError text={err} />
          <Button className="self-start" onClick={save} disabled={busy}>
            {busy ? (
              <Spinner data-icon="inline-start" />
            ) : (
              <SaveIcon data-icon="inline-start" />
            )}
            Save and re-plan
          </Button>
          {out && <EditOutcome r={out} />}
        </div>
      )}
    </Section>
  )
}

function QuestionEditor({ onSaved }: { onSaved: () => void }) {
  const [q, setQ] = React.useState("")
  const hits = useSearch<QuestionHit>(questionPath, q)
  const [cur, setCur] = React.useState<QuestionFull | null>(null)
  const [text, setText] = React.useState("")
  const [answer, setAnswer] = React.useState("")
  const [retired, setRetired] = React.useState(false)
  const [busy, setBusy] = React.useState(false)
  const [err, setErr] = React.useState<string | null>(null)
  const [out, setOut] = React.useState<EditResult | null>(null)
  async function choose(id: string) {
    setErr(null)
    setOut(null)
    try {
      const full = await api<QuestionFull>(
        `admin/lookup/question/${encodeURIComponent(id)}`
      )
      setCur(full)
      setText(full.question_text ?? "")
      setAnswer(full.answer ?? "")
      setRetired(full.retired)
    } catch (e) {
      setErr(errText(e))
    }
  }
  async function save() {
    if (!cur) return
    const body: Record<string, unknown> = {}
    if (text !== (cur.question_text ?? "")) body.question_text = text
    if (answer !== (cur.answer ?? "")) body.answer = answer
    if (retired !== cur.retired) body.retired = retired
    if (!Object.keys(body).length) return setErr("Nothing changed yet.")
    setBusy(true)
    setErr(null)
    try {
      const r = await api<EditResult>(
        `admin/edit/question/${encodeURIComponent(cur.id)}`,
        { method: "PATCH", body }
      )
      setOut(r)
      setCur({ ...cur, question_text: text, answer, retired })
      toast.success(r.message)
      onSaved()
    } catch (e) {
      setErr(errText(e))
    } finally {
      setBusy(false)
    }
  }
  return (
    <Section
      title="A question"
      hint="Text, answer key, or retire it. Students who answered it or have it planned are re-checked."
    >
      <div className="relative flex max-w-md items-center">
        <SearchIcon
          className="pointer-events-none absolute left-2.5 size-4 text-muted-foreground"
          aria-hidden
        />
        <Input
          aria-label="Find a question"
          placeholder="Question id or words in it"
          className="pl-8"
          value={q}
          onChange={(e) => setQ(e.target.value)}
        />
      </div>
      {hits && !cur && (
        <ul className="flex max-h-60 flex-col overflow-y-auto rounded-lg border text-sm">
          {hits.length === 0 && (
            <li className="p-2 text-muted-foreground">No question matches.</li>
          )}
          {hits.map((h) => (
            <li key={h.id}>
              <button
                type="button"
                className="flex w-full flex-col px-2.5 py-1.5 text-left hover:bg-muted"
                onClick={() => choose(h.id)}
              >
                <span className="font-mono text-xs">
                  {h.id}{" "}
                  <span className="text-muted-foreground">({h.format})</span>
                </span>
                <span className="line-clamp-1 text-muted-foreground">
                  {h.text}
                </span>
              </button>
            </li>
          ))}
        </ul>
      )}
      {cur && (
        <div className="flex flex-col gap-3">
          <p className="flex items-center gap-2 text-sm">
            <span className="font-mono text-xs">{cur.id}</span>
            <Badge variant="outline">{cur.format}</Badge>
            <Button size="sm" variant="ghost" onClick={() => setCur(null)}>
              Pick another
            </Button>
          </p>
          <div className="flex flex-col gap-1.5">
            <Label htmlFor="qtext">Question text</Label>
            <Textarea
              id="qtext"
              rows={5}
              value={text}
              onChange={(e) => setText(e.target.value)}
            />
          </div>
          <div className="flex flex-col gap-1.5">
            <Label htmlFor="qans">Answer key</Label>
            <Input
              id="qans"
              className="font-mono"
              value={answer}
              onChange={(e) => setAnswer(e.target.value)}
            />
            {Array.isArray(cur.options) && (
              <p className="text-xs text-muted-foreground">
                Options:{" "}
                {(cur.options as unknown[])
                  .map((o, i) => `${i}: ${String(o).slice(0, 40)}`)
                  .join(" · ")}
              </p>
            )}
          </div>
          <label className="flex items-center gap-2 text-sm">
            <Checkbox
              checked={retired}
              onCheckedChange={(v) => setRetired(Boolean(v))}
            />
            Retired (never served again)
          </label>
          <FieldError text={err} />
          <Button className="self-start" onClick={save} disabled={busy}>
            {busy ? (
              <Spinner data-icon="inline-start" />
            ) : (
              <SaveIcon data-icon="inline-start" />
            )}
            Save and re-check
          </Button>
          {out && <EditOutcome r={out} />}
        </div>
      )}
      {!cur && <FieldError text={err} />}
    </Section>
  )
}

const show = (v: unknown) =>
  v === null || v === undefined
    ? "–"
    : typeof v === "object"
      ? JSON.stringify(v)
      : String(v)
const STATUS: Record<string, string> = {
  applied: "Applied",
  refused: "Refused",
  reverted: "Reverted by a reset",
}

function AuditLog({ edits }: { edits: Edits }) {
  if (!edits.rows.length)
    return (
      <Empty>
        No edits yet. Edits from this page and from Adminer both land here.
      </Empty>
    )
  return (
    <TableBox>
      <thead>
        <tr>
          <th className={th}>When</th>
          <th className={th}>From</th>
          <th className={th}>What</th>
          <th className={th}>Before</th>
          <th className={th}>After</th>
          <th className={th}>Result</th>
          <th className={th}>Re-planned</th>
        </tr>
      </thead>
      <tbody>
        {edits.rows.map((r: AuditRow) => (
          <tr key={r.id}>
            <td className={td + " text-xs whitespace-nowrap"}>{clock(r.at)}</td>
            <td className={td}>
              {r.source === "database" ? "Adminer" : "Console"}
            </td>
            <td className={td}>
              {r.what}
              <span className="block font-mono text-xs text-muted-foreground">
                {r.target}
              </span>
            </td>
            <td
              className={td + " max-w-48 truncate text-xs"}
              title={show(r.before)}
            >
              {show(r.before)}
            </td>
            <td
              className={td + " max-w-48 truncate text-xs"}
              title={show(r.after)}
            >
              {show(r.after)}
            </td>
            <td className={td}>
              {STATUS[r.status] ?? r.status}
              {r.message && (
                <span className="block text-xs text-muted-foreground">
                  {r.message}
                </span>
              )}
            </td>
            <td className={td + " tabular-nums"}>
              {r.students_replanned} of {r.students_checked}
            </td>
          </tr>
        ))}
      </tbody>
    </TableBox>
  )
}

export function DataView() {
  const edits = useApi<Edits>("admin/edits?limit=100")
  return (
    <>
      <PageHead
        title="Edit data"
        line="Change a course or a question. Each edit takes effect at once: the students it touches are re-planned, and the edit is logged below."
      />
      <div className="grid gap-4 xl:grid-cols-2">
        <CourseEditor onSaved={edits.reload} />
        <QuestionEditor onSaved={edits.reload} />
      </div>
      <Section
        title="Edit log"
        hint={
          edits.data?.pending
            ? `${edits.data.pending} database edit${edits.data.pending === 1 ? "" : "s"} waiting to be applied.`
            : "Newest first."
        }
      >
        <p className="flex flex-wrap items-center gap-2 text-xs text-muted-foreground">
          Edits made straight in the database viewer (Adminer, port 8080) are
          caught and shown here too, marked &quot;Adminer&quot;.
          <Button
            size="sm"
            variant="ghost"
            render={
              <a
                href="http://localhost:8080/?pgsql=db&username=funda&db=funda"
                target="_blank"
                rel="noreferrer"
              />
            }
            nativeButton={false}
          >
            <DatabaseIcon data-icon="inline-start" />
            Open Adminer
          </Button>
        </p>
        {edits.error ? (
          <ErrorState error={edits.error} onRetry={edits.reload} />
        ) : !edits.data ? (
          <Loading step="Reading the edit log…" rows={2} />
        ) : (
          <AuditLog edits={edits.data} />
        )}
      </Section>
    </>
  )
}
