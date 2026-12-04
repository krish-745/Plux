"use client"

import * as React from "react"
import { CheckIcon, PlusIcon, SearchIcon, Undo2Icon, XIcon } from "lucide-react"

import { Badge } from "@/components/ui/badge"
import { Button } from "@/components/ui/button"
import { Input } from "@/components/ui/input"
import { Label } from "@/components/ui/label"
import { Spinner } from "@/components/ui/spinner"
import { Textarea } from "@/components/ui/textarea"
import { ErrorState, Loading } from "@/components/funda/states"
import { sel } from "@/components/admin/a-edit"
import { Empty, PageHead, Section } from "@/components/admin/a-shared"
import { api } from "@/lib/api"
import {
  addCourseSet,
  COURSE_GRAPH,
  editCourseSet,
  moveCourseSet,
  refusalLines,
  type AddForm,
  type ChangeSet,
  type CourseType,
  type EditForm,
  type Mode,
  type MoveForm,
} from "@/lib/course-change-set"

type Mapping = {
  skill?: string
  topic?: string
  name?: string
  status?: string
  why?: string
  mapped?: boolean
  reason?: string
  [k: string]: unknown
}
type Preview = {
  title: string
  warnings?: string[]
  mapping?: Mapping[] | { mapped?: Mapping[]; unmapped?: Mapping[] }
  planner?: {
    students_to_replan?: unknown[] | number
    moved?: unknown[] | number
  }
  [k: string]: unknown
}
type Applied = {
  id: number
  applied_at: string
  follow_up?: { error?: string } | string | null
  title?: string
}
type HistoryRow = {
  id: number
  title: string
  status: string
  applied_at: string
}
type CourseHit = { code: string; name: string; credits: number | null }

const count = (v: unknown) =>
  Array.isArray(v) ? v.length : typeof v === "number" ? v : 0
const when = (iso: string) => new Date(iso).toLocaleString()
const asText = (v: unknown) =>
  typeof v === "string" ? v : v == null ? "" : JSON.stringify(v)

/** Our own call: the shared api() keeps only a string error, and a refusal's detail is a list of checks. */
async function call<T>(path: string, body?: unknown): Promise<T> {
  const r = await fetch(`/api/${path}`, {
    method: body === undefined ? "GET" : "POST",
    headers: { "content-type": "application/json" },
    body: body === undefined ? undefined : JSON.stringify(body),
    cache: "no-store",
  })
  if (!r.ok) {
    let detail: unknown = `Something went wrong (${r.status}).`
    try {
      detail = (await r.json()).detail
    } catch {}
    throw Object.assign(new Error("refused"), { lines: refusalLines(detail) })
  }
  return r.json() as Promise<T>
}
const linesOf = (e: unknown) =>
  (e as { lines?: string[] }).lines ?? ["Something went wrong."]

function CoursePick({
  value,
  onPick,
}: {
  value: string
  onPick: (code: string) => void
}) {
  const [q, setQ] = React.useState("")
  const [hits, setHits] = React.useState<CourseHit[] | null>(null)
  React.useEffect(() => {
    if (q.trim().length < 2) return
    let live = true
    const t = setTimeout(() => {
      api<{ rows: CourseHit[] }>(
        `admin/lookup/courses?q=${encodeURIComponent(q)}`
      )
        .then((r) => live && setHits(r.rows))
        .catch(() => live && setHits([]))
    }, 250)
    return () => {
      live = false
      clearTimeout(t)
    }
  }, [q])
  if (value)
    return (
      <p className="flex items-center gap-2 text-sm">
        <span className="font-mono text-xs">{value}</span>
        <Button size="sm" variant="ghost" onClick={() => onPick("")}>
          Pick another
        </Button>
      </p>
    )
  const shown = q.trim().length < 2 ? null : hits
  return (
    <div className="flex flex-col gap-2">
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
      {shown && (
        <ul className="flex max-h-60 flex-col overflow-y-auto rounded-lg border text-sm">
          {shown.length === 0 && (
            <li className="p-2 text-muted-foreground">No course matches.</li>
          )}
          {shown.map((c) => (
            <li key={c.code}>
              <button
                type="button"
                className="flex w-full gap-2 px-2.5 py-1.5 text-left hover:bg-muted"
                onClick={() => onPick(c.code)}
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
    </div>
  )
}

function Field({
  id,
  label,
  children,
}: {
  id: string
  label: string
  children: React.ReactNode
}) {
  return (
    <div className="flex flex-col gap-1.5">
      <Label htmlFor={id}>{label}</Label>
      {children}
    </div>
  )
}

const emptyAdd: AddForm = {
  id: "",
  name: "",
  semester: "",
  credits: "",
  courseType: "Core",
  ltpc: "",
  programmes: "",
  topics: "",
}
const emptyEdit: EditForm = {
  courseId: "",
  credits: "",
  syllabus: "",
  addRequires: [],
  removeRequires: [],
}
const emptyMove: MoveForm = { courseId: "", semester: "" }

type Pair = { skill: string; requires: string }
function PairList({
  title,
  items,
  onChange,
}: {
  title: string
  items: Pair[]
  onChange: (p: Pair[]) => void
}) {
  const set = (i: number, k: keyof Pair, v: string) =>
    onChange(items.map((p, j) => (j === i ? { ...p, [k]: v } : p)))
  return (
    <fieldset className="flex flex-col gap-2">
      <legend className="text-sm font-medium">{title}</legend>
      {items.map((p, i) => (
        <div key={i} className="flex flex-wrap items-center gap-2">
          <Input
            aria-label={`${title}: skill ${i + 1}`}
            placeholder="skill id"
            className="w-44 font-mono text-xs"
            value={p.skill}
            onChange={(e) => set(i, "skill", e.target.value)}
          />
          <span className="text-xs text-muted-foreground">needs</span>
          <Input
            aria-label={`${title}: needs skill ${i + 1}`}
            placeholder="skill id"
            className="w-44 font-mono text-xs"
            value={p.requires}
            onChange={(e) => set(i, "requires", e.target.value)}
          />
          <Button
            size="icon-sm"
            variant="ghost"
            aria-label="Remove this row"
            onClick={() => onChange(items.filter((_, j) => j !== i))}
          >
            <XIcon />
          </Button>
        </div>
      ))}
      <Button
        size="sm"
        variant="outline"
        className="self-start"
        onClick={() => onChange([...items, { skill: "", requires: "" }])}
      >
        <PlusIcon data-icon="inline-start" />
        Add a row
      </Button>
    </fieldset>
  )
}

export function CoursesView() {
  const [mode, setMode] = React.useState<Mode>("add")
  const [add, setAdd] = React.useState(emptyAdd)
  const [edit, setEdit] = React.useState(emptyEdit)
  const [move, setMove] = React.useState(emptyMove)
  const [preview, setPreview] = React.useState<{
    key: string
    data: Preview
  } | null>(null)
  const [receipt, setReceipt] = React.useState<Applied | null>(null)
  const [errs, setErrs] = React.useState<string[]>([])
  const [busy, setBusy] = React.useState<"preview" | "apply" | "undo" | null>(
    null
  )
  const [hist, setHist] = React.useState<{
    rows?: HistoryRow[]
    error?: Error
  } | null>(null)
  const [tick, setTick] = React.useState(0)

  React.useEffect(() => {
    let live = true
    call<HistoryRow[]>(`admin/course-changes?graph=${COURSE_GRAPH}`)
      .then((rows) => live && setHist({ rows }))
      .catch(
        () =>
          live &&
          setHist({ error: new Error("The change history didn't load.") })
      )
    return () => {
      live = false
    }
  }, [tick])

  const built: ChangeSet | string =
    mode === "add"
      ? addCourseSet(add)
      : mode === "edit"
        ? editCourseSet(edit)
        : moveCourseSet(move)
  const key = typeof built === "string" ? "" : JSON.stringify(built)
  const fresh = preview !== null && preview.key === key && key !== ""

  async function run(kind: "preview" | "apply") {
    if (typeof built === "string") return setErrs([built])
    setBusy(kind)
    setErrs([])
    try {
      if (kind === "preview") {
        setReceipt(null)
        setPreview({
          key,
          data: await call<Preview>("admin/course-changes/preview", built),
        })
      } else {
        setReceipt(await call<Applied>("admin/course-changes/apply", built))
        setPreview(null)
        setTick((t) => t + 1)
      }
    } catch (e) {
      setErrs(linesOf(e))
    } finally {
      setBusy(null)
    }
  }
  async function undo(id: number) {
    setBusy("undo")
    setErrs([])
    try {
      await call(`admin/course-changes/${id}/revert`, {})
      setReceipt(null)
      setTick((t) => t + 1)
    } catch (e) {
      setErrs(linesOf(e))
    } finally {
      setBusy(null)
    }
  }

  const newest = hist?.rows?.find((r) => r.status === "applied")
  const pv = preview?.data
  const mapping = pv?.mapping
  const mapped = Array.isArray(mapping)
    ? mapping.filter((m) => m.mapped !== false && m.status !== "unmapped")
    : (mapping?.mapped ?? [])
  const unmapped = Array.isArray(mapping)
    ? mapping.filter((m) => m.mapped === false || m.status === "unmapped")
    : (mapping?.unmapped ?? [])
  const nStudents = count(pv?.planner?.students_to_replan)
  const followErr =
    receipt && typeof receipt.follow_up === "object" && receipt.follow_up
      ? receipt.follow_up.error
      : null

  return (
    <div className="funda-admin flex flex-col gap-4">
      <PageHead
        title="Courses"
        line="Add, edit or move a course. You always see who it changes before anything is saved."
      />

      <div
        role="group"
        aria-label="What to do"
        className="flex flex-wrap gap-1.5"
      >
        {(["add", "edit", "move"] as Mode[]).map((m) => (
          <Button
            key={m}
            size="sm"
            variant={mode === m ? "default" : "outline"}
            aria-pressed={mode === m}
            onClick={() => {
              setMode(m)
              setErrs([])
              setReceipt(null)
            }}
          >
            {m === "add"
              ? "Add course"
              : m === "edit"
                ? "Edit course"
                : "Move course"}
          </Button>
        ))}
      </div>

      <Section
        title={
          mode === "add"
            ? "A new course"
            : mode === "edit"
              ? "Edit a course"
              : "Move a course"
        }
      >
        {mode === "add" && (
          <div className="grid max-w-2xl gap-3 sm:grid-cols-2">
            <Field id="c-id" label="Course code">
              <Input
                id="c-id"
                value={add.id}
                onChange={(e) => setAdd({ ...add, id: e.target.value })}
              />
            </Field>
            <Field id="c-name" label="Name">
              <Input
                id="c-name"
                value={add.name}
                onChange={(e) => setAdd({ ...add, name: e.target.value })}
              />
            </Field>
            <Field id="c-sem" label="Semester (1 to 8)">
              <Input
                id="c-sem"
                inputMode="numeric"
                className="tabular-nums"
                value={add.semester}
                onChange={(e) => setAdd({ ...add, semester: e.target.value })}
              />
            </Field>
            <Field id="c-cr" label="Credits">
              <Input
                id="c-cr"
                inputMode="decimal"
                className="tabular-nums"
                value={add.credits}
                onChange={(e) => setAdd({ ...add, credits: e.target.value })}
              />
            </Field>
            <Field id="c-type" label="Type">
              <select
                id="c-type"
                className={sel}
                value={add.courseType}
                onChange={(e) =>
                  setAdd({ ...add, courseType: e.target.value as CourseType })
                }
              >
                <option value="Core">Core</option>
                <option value="DE">Department elective</option>
                <option value="IDE">Institute elective</option>
              </select>
            </Field>
            <Field id="c-ltpc" label="Hours (L-T-P-C)">
              <Input
                id="c-ltpc"
                placeholder="3-0-0-3"
                className="tabular-nums"
                value={add.ltpc}
                onChange={(e) => setAdd({ ...add, ltpc: e.target.value })}
              />
            </Field>
            <div className="sm:col-span-2">
              <Field id="c-prog" label="Programmes (comma separated)">
                <Input
                  id="c-prog"
                  value={add.programmes}
                  onChange={(e) =>
                    setAdd({ ...add, programmes: e.target.value })
                  }
                />
              </Field>
            </div>
            <div className="sm:col-span-2">
              <Field
                id="c-top"
                label="Syllabus topics, one per line (optional)"
              >
                <Textarea
                  id="c-top"
                  rows={4}
                  value={add.topics}
                  onChange={(e) => setAdd({ ...add, topics: e.target.value })}
                />
              </Field>
            </div>
          </div>
        )}
        {mode === "edit" && (
          <div className="flex max-w-2xl flex-col gap-3">
            <CoursePick
              value={edit.courseId}
              onPick={(c) => setEdit({ ...edit, courseId: c })}
            />
            {edit.courseId && (
              <>
                <Field id="e-cr" label="New credits (leave empty to keep)">
                  <Input
                    id="e-cr"
                    inputMode="decimal"
                    className="w-32 tabular-nums"
                    value={edit.credits}
                    onChange={(e) =>
                      setEdit({ ...edit, credits: e.target.value })
                    }
                  />
                </Field>
                <Field id="e-syl" label="Add syllabus text (optional)">
                  <Textarea
                    id="e-syl"
                    rows={5}
                    value={edit.syllabus}
                    onChange={(e) =>
                      setEdit({ ...edit, syllabus: e.target.value })
                    }
                  />
                </Field>
                <PairList
                  title="Add a prerequisite between skills"
                  items={edit.addRequires}
                  onChange={(addRequires) => setEdit({ ...edit, addRequires })}
                />
                <PairList
                  title="Remove a prerequisite between skills"
                  items={edit.removeRequires}
                  onChange={(removeRequires) =>
                    setEdit({ ...edit, removeRequires })
                  }
                />
              </>
            )}
          </div>
        )}
        {mode === "move" && (
          <div className="flex max-w-2xl flex-col gap-3">
            <CoursePick
              value={move.courseId}
              onPick={(c) => setMove({ ...move, courseId: c })}
            />
            {move.courseId && (
              <Field id="m-sem" label="Move to semester (1 to 8)">
                <Input
                  id="m-sem"
                  inputMode="numeric"
                  className="w-32 tabular-nums"
                  value={move.semester}
                  onChange={(e) =>
                    setMove({ ...move, semester: e.target.value })
                  }
                />
              </Field>
            )}
          </div>
        )}

        {errs.length > 0 && (
          <div
            role="alert"
            className="flex flex-col gap-1 rounded-lg border border-destructive/40 p-3 text-sm text-destructive"
          >
            <p className="font-medium">Nothing was changed.</p>
            <ul className="ml-4 list-disc">
              {errs.map((m, i) => (
                <li key={i}>{m}</li>
              ))}
            </ul>
          </div>
        )}
        <div className="flex flex-wrap items-center gap-2">
          <Button
            variant="outline"
            onClick={() => run("preview")}
            disabled={busy !== null}
          >
            {busy === "preview" && <Spinner data-icon="inline-start" />}
            Preview
          </Button>
          <Button
            onClick={() => run("apply")}
            disabled={busy !== null || !fresh}
          >
            {busy === "apply" ? (
              <Spinner data-icon="inline-start" />
            ) : (
              <CheckIcon data-icon="inline-start" />
            )}
            Apply change
          </Button>
          {!fresh && (
            <span className="text-xs text-muted-foreground">
              Preview this change first.
            </span>
          )}
        </div>
      </Section>

      {pv && fresh && (
        <Section title="Preview" hint="Nothing is saved yet.">
          <p role="status" className="text-sm font-medium tabular-nums">
            Nothing is saved yet. {nStudents} student
            {nStudents === 1 ? "" : "s"} would get a new plan.
            {count(pv.planner?.moved) > 0 && (
              <span className="font-normal text-muted-foreground">
                {" "}
                {count(pv.planner?.moved)} moved.
              </span>
            )}
          </p>
          {(pv.warnings ?? []).length > 0 ? (
            <ul className="ml-4 flex list-disc flex-col gap-1 text-sm">
              {(pv.warnings ?? []).map((w, i) => (
                <li key={i}>{asText(w)}</li>
              ))}
            </ul>
          ) : (
            <p className="text-sm text-muted-foreground">
              All checks passed, no warnings.
            </p>
          )}
          <div className="grid gap-3 sm:grid-cols-2">
            <div className="flex flex-col gap-1">
              <h3 className="text-sm font-medium">
                Mapped skills <Badge variant="secondary">{mapped.length}</Badge>
              </h3>
              {mapped.length === 0 ? (
                <p className="text-sm text-muted-foreground">None.</p>
              ) : (
                <ul className="ml-4 list-disc text-sm">
                  {mapped.map((m, i) => (
                    <li key={i}>{asText(m.name ?? m.skill ?? m.topic ?? m)}</li>
                  ))}
                </ul>
              )}
            </div>
            <div className="flex flex-col gap-1">
              <h3 className="text-sm font-medium">
                Topics not mapped{" "}
                <Badge variant="secondary">{unmapped.length}</Badge>
              </h3>
              {unmapped.length === 0 ? (
                <p className="text-sm text-muted-foreground">None.</p>
              ) : (
                <ul className="ml-4 list-disc text-sm">
                  {unmapped.map((m, i) => (
                    <li key={i}>
                      {asText(m.name ?? m.topic ?? m.skill ?? "")}
                      {(m.why ?? m.reason) ? (
                        <span className="text-muted-foreground">
                          {" "}
                          because {asText(m.why ?? m.reason)}
                        </span>
                      ) : null}
                    </li>
                  ))}
                </ul>
              )}
            </div>
          </div>
        </Section>
      )}

      {receipt && (
        <Section title="Applied">
          <div role="status" className="flex flex-col gap-1 text-sm">
            <p>
              Change <span className="font-mono">#{receipt.id}</span> saved on{" "}
              {when(receipt.applied_at)}.
            </p>
            {followErr ? (
              <p className="text-destructive">Follow-up failed: {followErr}</p>
            ) : (
              <p className="text-muted-foreground">
                Follow-up:{" "}
                {receipt.follow_up
                  ? asText(
                      typeof receipt.follow_up === "string"
                        ? receipt.follow_up
                        : "done"
                    )
                  : "none needed"}
                .
              </p>
            )}
          </div>
          <Button
            className="self-start"
            variant="outline"
            onClick={() => undo(receipt.id)}
            disabled={busy !== null}
          >
            {busy === "undo" ? (
              <Spinner data-icon="inline-start" />
            ) : (
              <Undo2Icon data-icon="inline-start" />
            )}
            Undo this change
          </Button>
        </Section>
      )}

      <Section
        title="History"
        hint="Only the newest applied change can be undone."
      >
        {!hist ? (
          <Loading step="Loading the change history" rows={2} />
        ) : hist.error ? (
          <ErrorState
            error={hist.error}
            onRetry={() => setTick((t) => t + 1)}
          />
        ) : !hist.rows?.length ? (
          <Empty>No course changes yet.</Empty>
        ) : (
          <ul className="flex flex-col divide-y rounded-lg border text-sm">
            {hist.rows.map((r) => (
              <li
                key={r.id}
                className="flex flex-wrap items-center gap-2 px-3 py-2"
              >
                <span className="font-mono text-xs">#{r.id}</span>
                <span className="min-w-0 flex-1">{r.title}</span>
                <Badge
                  variant={r.status === "applied" ? "secondary" : "outline"}
                >
                  {r.status}
                </Badge>
                <span className="text-xs text-muted-foreground tabular-nums">
                  {when(r.applied_at)}
                </span>
                {newest?.id === r.id && (
                  <Button
                    size="sm"
                    variant="outline"
                    onClick={() => undo(r.id)}
                    disabled={busy !== null}
                  >
                    <Undo2Icon data-icon="inline-start" />
                    Undo
                  </Button>
                )}
              </li>
            ))}
          </ul>
        )}
      </Section>
    </div>
  )
}
