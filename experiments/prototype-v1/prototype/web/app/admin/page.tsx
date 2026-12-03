"use client"

import * as React from "react"
import Link from "next/link"
import { useSearchParams } from "next/navigation"
import {
  ArrowLeftIcon,
  CalendarPlusIcon,
  DatabaseIcon,
  RotateCcwIcon,
  TrendingDownIcon,
  TrendingUpIcon,
} from "lucide-react"
import { toast } from "sonner"

import { Badge } from "@/components/ui/badge"
import { Button } from "@/components/ui/button"
import { Card, CardContent, CardDescription, CardFooter, CardHeader, CardTitle } from "@/components/ui/card"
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
import { Field, FieldDescription, FieldGroup, FieldLabel } from "@/components/ui/field"
import { Input } from "@/components/ui/input"
import { Spinner } from "@/components/ui/spinner"
import { ToggleGroup, ToggleGroupItem } from "@/components/ui/toggle-group"
import { ErrorState, Loading } from "@/components/funda/states"
import { dayLabel, post, type AdminStatus, type Change, type Model } from "@/lib/api"
import { refreshAll, useApi } from "@/lib/use-api"

type SimOut = {
  answered: number
  blocks: number
  version_from: number
  version_to: number
  triggers: string[]
  change: Change | null
  day: number
}

function AdminInner() {
  const params = useSearchParams()
  const { data, error, reload } = useApi<AdminStatus>("admin/status")
  const [sid, setSid] = React.useState(params.get("from") ?? "S028")
  const [busy, setBusy] = React.useState<string | null>(null)
  const [last, setLast] = React.useState<SimOut | null>(null)
  const model = useApi<Model>(`students/${sid}/model`)
  const [eventId, setEventId] = React.useState("")
  const [score, setScore] = React.useState("100")

  async function act(name: string, fn: () => Promise<unknown>, done: string) {
    setBusy(name)
    try {
      await fn()
      toast.success(done)
      refreshAll()
    } catch (e) {
      toast.error((e as Error).message)
    } finally {
      setBusy(null)
    }
  }

  if (error) return <ErrorState error={error} onRetry={reload} />
  if (!data) return <Loading step="Reading the engine's status…" />
  const me = data.students.find((s) => s.id === sid)
  const pf = data.llm.preflight

  return (
    <div className="flex flex-col gap-6">
      <div className="flex flex-wrap items-end justify-between gap-4">
        <div className="flex flex-col gap-1">
          <Button variant="ghost" size="sm" className="self-start" render={<Link href={`/s/${sid}`} />}>
            <ArrowLeftIcon data-icon="inline-start" />
            Back to {sid}
          </Button>
          <h1 className="text-3xl font-semibold">Admin</h1>
          <p className="text-sm text-muted-foreground">For the demo: move time, simulate a student, reset to seed.</p>
        </div>
        <ToggleGroup aria-label="Student" variant="outline" value={[sid]} onValueChange={(v) => v[0] && setSid(v[0])}>
          {data.students.map((s) => (
            <ToggleGroupItem key={s.id} value={s.id}>
              {s.id}
            </ToggleGroupItem>
          ))}
        </ToggleGroup>
      </div>

      <div className="grid gap-4 md:grid-cols-2">
        <Card>
          <CardHeader>
            <CardTitle className="font-heading text-lg">Time machine</CardTitle>
            <CardDescription className="num">
              {sid} is on {me ? dayLabel(me.day) : "…"}, plan version {me?.version ?? "…"}
            </CardDescription>
          </CardHeader>
          <CardContent className="flex flex-col gap-3">
            <p className="text-sm text-muted-foreground">
              A simulated week answers every question in the week the way a strong (90% right) or weak (25% right)
              student would, re-planning after each topic, then moves the clock a week. Same seed, same answers.
            </p>
            {last && (
              <div className="rounded-lg bg-muted p-3 text-sm" role="status">
                <p className="num">
                  {last.answered} answers over {last.blocks} topics. Plan v{last.version_from} → v{last.version_to}.
                </p>
                {last.triggers.length > 0 && (
                  <div className="mt-2 flex flex-wrap gap-1">
                    {last.triggers.map((t) => (
                      <Badge key={t} variant="outline" className="font-mono text-[0.7rem]">
                        {t}
                      </Badge>
                    ))}
                  </div>
                )}
                {last.change && <p className="mt-2 text-muted-foreground">{last.change.text}</p>}
              </div>
            )}
          </CardContent>
          <CardFooter className="flex flex-wrap gap-2">
            <Button
              disabled={!!busy}
              onClick={() =>
                act("strong", async () => setLast(await post<SimOut>(`sim/${sid}/week`, { quality: "strong" })), "Strong week done.")
              }
            >
              {busy === "strong" ? <Spinner data-icon="inline-start" /> : <TrendingUpIcon data-icon="inline-start" />}
              Simulate a strong week
            </Button>
            <Button
              variant="outline"
              disabled={!!busy}
              onClick={() =>
                act("weak", async () => setLast(await post<SimOut>(`sim/${sid}/week`, { quality: "weak" })), "Weak week done.")
              }
            >
              {busy === "weak" ? <Spinner data-icon="inline-start" /> : <TrendingDownIcon data-icon="inline-start" />}
              Simulate a weak week
            </Button>
            <Button
              variant="ghost"
              disabled={!!busy}
              onClick={() => act("day", () => post(`students/${sid}/clock/advance`, { days: 7 }), "A week passed.")}
            >
              <CalendarPlusIcon data-icon="inline-start" />
              Skip a week
            </Button>
          </CardFooter>
        </Card>

        <Card>
          <CardHeader>
            <CardTitle className="font-heading text-lg">The model</CardTitle>
            <CardDescription className="font-mono text-xs break-all">{data.llm.model || "none set"}</CardDescription>
          </CardHeader>
          <CardContent className="flex flex-col gap-3 text-sm">
            <p className="flex items-center gap-2">
              {pf?.ok ? (
                <Badge>Answering</Badge>
              ) : (
                <Badge variant="destructive">{data.llm.model ? "Not answering" : "Off"}</Badge>
              )}
              {pf?.ms !== undefined && <span className="num text-muted-foreground">check took {pf.ms} ms</span>}
            </p>
            <p className="text-muted-foreground">
              Plans and grades never wait on it. Without it, every explanation and reply falls back to wording built
              from the plan itself.
            </p>
            <dl className="num grid grid-cols-2 gap-2 text-xs">
              <div>
                <dt className="text-muted-foreground">Calls</dt>
                <dd>{Object.values(data.llm.calls ?? {}).reduce((a, b) => a + b, 0)}</dd>
              </div>
              <div>
                <dt className="text-muted-foreground">Fell back</dt>
                <dd>{Object.values(data.llm.fallbacks ?? {}).reduce((a, b) => a + b, 0)}</dd>
              </div>
              <div>
                <dt className="text-muted-foreground">Typical reply</dt>
                <dd>{data.llm.latency_p50_ms ? `${data.llm.latency_p50_ms} ms` : "–"}</dd>
              </div>
              <div>
                <dt className="text-muted-foreground">Explanations</dt>
                <dd>
                  {Object.entries(data.explanations)
                    .map(([k, v]) => `${v} ${k === "llm" ? "worded" : k}`)
                    .join(", ") || "0"}
                </dd>
              </div>
            </dl>
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <CardTitle className="font-heading text-lg">Edit a score</CardTitle>
            <CardDescription>Change one recorded answer; the plan re-plans on the corrected evidence.</CardDescription>
          </CardHeader>
          <CardContent>
            <FieldGroup>
              <Field>
                <FieldLabel htmlFor="ev">Answer</FieldLabel>
                <select
                  id="ev"
                  value={eventId}
                  onChange={(e) => setEventId(e.target.value)}
                  className="h-8 rounded-lg border border-input bg-transparent px-2 text-sm"
                >
                  <option value="">Pick a recent answer…</option>
                  {(model.data?.evidence ?? []).slice(0, 20).map((e) => (
                    <option key={e.event_id} value={e.event_id}>
                      #{e.event_id} {e.topic_name.slice(0, 50)} ({e.score >= 50 ? "right" : "missed"})
                    </option>
                  ))}
                </select>
              </Field>
              <Field>
                <FieldLabel htmlFor="sc">New score (0 to 100)</FieldLabel>
                <Input
                  id="sc"
                  inputMode="numeric"
                  className="num max-w-32"
                  value={score}
                  onChange={(e) => setScore(e.target.value)}
                />
                <FieldDescription>100 marks it right, 0 marks it missed.</FieldDescription>
              </Field>
            </FieldGroup>
          </CardContent>
          <CardFooter>
            <Button
              variant="outline"
              disabled={!eventId || !!busy}
              onClick={() =>
                act(
                  "score",
                  () => post("admin/score", { student_id: sid, event_id: Number(eventId), score: Number(score) }),
                  "Score changed and the plan re-planned."
                )
              }
            >
              Save and re-plan
            </Button>
          </CardFooter>
        </Card>

        <Card>
          <CardHeader>
            <CardTitle className="font-heading text-lg">Data</CardTitle>
            <CardDescription>Seed data, a reset, and a way to look inside.</CardDescription>
          </CardHeader>
          <CardContent className="flex flex-col gap-3 text-sm text-muted-foreground">
            <p>
              Reset puts all three students back to their seed profile and first plan. The database viewer (Adminer)
              runs beside the app; log in with server <span className="font-mono">db</span>, user and password{" "}
              <span className="font-mono">funda</span>.
            </p>
          </CardContent>
          <CardFooter className="flex flex-wrap gap-2">
            <Dialog>
              <DialogTrigger render={<Button variant="destructive" disabled={!!busy} />}>
                <RotateCcwIcon data-icon="inline-start" />
                Reset to seed
              </DialogTrigger>
              <DialogContent>
                <DialogHeader>
                  <DialogTitle>Reset every student?</DialogTitle>
                  <DialogDescription>
                    All answers, plan versions, conversations and memories go. The seed profiles and graph stay.
                  </DialogDescription>
                </DialogHeader>
                <DialogFooter>
                  <DialogClose render={<Button variant="outline" />}>Cancel</DialogClose>
                  <DialogClose
                    render={
                      <Button
                        variant="destructive"
                        onClick={() => {
                          setLast(null)
                          act("reset", () => post("admin/reset"), "Back to the seed.")
                        }}
                      />
                    }
                  >
                    Reset
                  </DialogClose>
                </DialogFooter>
              </DialogContent>
            </Dialog>
            <Button
              variant="outline"
              render={<a href="http://localhost:8080/?pgsql=db&username=funda&db=funda" target="_blank" rel="noreferrer" />}
            >
              <DatabaseIcon data-icon="inline-start" />
              Open the database viewer
            </Button>
          </CardFooter>
        </Card>
      </div>

      <Card>
        <CardHeader>
          <CardTitle className="font-heading text-lg">Reported questions</CardTitle>
          <CardDescription>What students flagged. Answer keys in this build aren&apos;t all reviewed yet.</CardDescription>
        </CardHeader>
        <CardContent>
          {data.flags.length ? (
            <ul className="flex flex-col gap-2 text-sm">
              {data.flags.map((f, i) => (
                <li key={i} className="flex flex-wrap items-baseline gap-2">
                  <Badge variant="outline">{f.reason.replaceAll("_", " ")}</Badge>
                  <span className="font-mono text-xs">{f.question_id}</span>
                  {f.note && <span className="text-muted-foreground">{f.note}</span>}
                </li>
              ))}
            </ul>
          ) : (
            <p className="text-sm text-muted-foreground">No reports yet.</p>
          )}
        </CardContent>
      </Card>
    </div>
  )
}

export default function AdminPage() {
  return (
    <main className="mx-auto w-full max-w-6xl px-4 py-8">
      <React.Suspense fallback={<Loading step="Opening admin…" />}>
        <AdminInner />
      </React.Suspense>
    </main>
  )
}
