"use client"

import * as React from "react"
import { PlayIcon, Trash2Icon } from "lucide-react"
import { toast } from "sonner"

import { Button } from "@/components/ui/button"
import { Input } from "@/components/ui/input"
import { Spinner } from "@/components/ui/spinner"
import { ErrorState, Loading } from "@/components/funda/states"
import { PageHead, Section, TableBox, TagPill, td, th, usePoll } from "@/components/admin/b-common"
import { ComparePanel, ScenarioPanel } from "@/components/admin/b-time-detail"
import { del, post } from "@/lib/api"
import { useApi } from "@/lib/use-api"
import type { AdminStudents, Personas, ScenarioList, ScenarioRow } from "@/lib/admin-b"

const STATE_WORD: Record<string, string> = {
  queued: "Waiting", running: "Running", done: "Done", failed: "Failed", cancelled: "Stopped", interrupted: "Interrupted",
}

function NewScenario({ onStarted, formRef }: { onStarted: (id: string) => void; formRef: React.RefObject<HTMLDivElement | null> }) {
  const students = useApi<AdminStudents>("admin/students")
  const personas = useApi<Personas>("admin/time/personas")
  const [whole, setWhole] = React.useState(true)
  const [picked, setPicked] = React.useState<string[]>([])
  const [persona, setPersona] = React.useState("as_profile")
  const [days, setDays] = React.useState("14")
  const [seed, setSeed] = React.useState("0")
  const [busy, setBusy] = React.useState(false)
  const [err, setErr] = React.useState<string | null>(null)
  const plain = personas.data?.personas.find((p) => p.id === persona)?.plain
  const nDays = Number(days)
  const daysBad = !Number.isInteger(nDays) || nDays < 1 || nDays > 60
  const noStudents = !whole && picked.length === 0

  async function start(e: React.FormEvent) {
    e.preventDefault()
    setBusy(true)
    setErr(null)
    toast.info("Starting the scenario…")
    try {
      const r = await post<ScenarioRow>("admin/time/scenarios", {
        students: whole ? "cohort" : picked, persona, days: nDays, seed: Number(seed) || 0,
      })
      onStarted(r.id)
    } catch (x) {
      setErr((x as Error).message)
    } finally {
      setBusy(false)
    }
  }

  return (
    <div ref={formRef}>
      <Section title="Start a scenario" hint="Students live forward for some days on throwaway copies. The real students are not changed. Everything here is Simulated.">
        {students.error ? <ErrorState error={students.error} onRetry={students.reload} /> : !students.data || !personas.data ? (
          <Loading step="Reading students and behaviours…" rows={1} />
        ) : (
          <form onSubmit={start} className="flex flex-col gap-4">
            <fieldset className="flex flex-col gap-2">
              <legend className="mb-1 text-sm font-medium">Students</legend>
              <label className="flex items-center gap-2 text-sm">
                <input type="radio" name="who" checked={whole} onChange={() => setWhole(true)} className="size-4" />
                Whole cohort ({students.data.students.length} students)
              </label>
              {whole && <p className="pl-6 text-xs text-muted-foreground">The whole cohort takes minutes. You can watch the progress below.</p>}
              <label className="flex items-center gap-2 text-sm">
                <input type="radio" name="who" checked={!whole} onChange={() => setWhole(false)} className="size-4" />
                Pick some
              </label>
              {!whole && (
                <div className="flex max-h-48 flex-wrap gap-x-4 gap-y-1 overflow-y-auto pl-6">
                  {students.data.students.map((s) => (
                    <label key={s.id} className="flex min-h-6 items-center gap-1.5 text-sm">
                      <input type="checkbox" className="size-4" checked={picked.includes(s.id)}
                        onChange={(e) => setPicked((p) => (e.target.checked ? [...p, s.id] : p.filter((x) => x !== s.id)))} />
                      {s.label || s.id} <span className="text-xs text-muted-foreground">({s.tag})</span>
                    </label>
                  ))}
                </div>
              )}
              {noStudents && <p className="pl-6 text-xs text-destructive">Pick at least one student, or use the whole cohort.</p>}
            </fieldset>

            <div className="flex flex-col gap-1">
              <label htmlFor="tm-persona" className="text-sm font-medium">How the students behave</label>
              <select id="tm-persona" value={persona} onChange={(e) => setPersona(e.target.value)} className="h-9 max-w-80 rounded-lg border border-input bg-transparent px-2 text-sm">
                {personas.data.personas.map((p) => <option key={p.id} value={p.id}>{p.name}</option>)}
              </select>
              {plain && <p className="text-xs text-muted-foreground text-pretty">{plain}</p>}
            </div>

            <div className="flex flex-wrap gap-4">
              <div className="flex flex-col gap-1">
                <label htmlFor="tm-days" className="text-sm font-medium">Days (1 to 60)</label>
                <Input id="tm-days" inputMode="numeric" className="w-24 tabular-nums" value={days} onChange={(e) => setDays(e.target.value)} aria-invalid={daysBad} />
                {daysBad && <p className="text-xs text-destructive">Enter a whole number from 1 to 60.</p>}
              </div>
              <div className="flex flex-col gap-1">
                <label htmlFor="tm-seed" className="text-sm font-medium">Seed</label>
                <Input id="tm-seed" inputMode="numeric" className="w-28 tabular-nums" value={seed} onChange={(e) => setSeed(e.target.value)} />
                <p className="text-xs text-muted-foreground">Same seed, same run.</p>
              </div>
            </div>
            {err && <p className="text-sm text-destructive" role="alert">{err}</p>}
            <div><Button type="submit" disabled={busy || daysBad || noStudents}>
              {busy ? <Spinner data-icon="inline-start" /> : <PlayIcon data-icon="inline-start" />}
              Start the scenario
            </Button></div>
          </form>
        )}
      </Section>
    </div>
  )
}

export default function TimeView() {
  const list = useApi<ScenarioList>("admin/time/scenarios")
  const [sel, setSel] = React.useState<string | null>(null)
  const [cmp, setCmp] = React.useState<string[]>([])
  const [showCmp, setShowCmp] = React.useState(false)
  const [deleting, setDeleting] = React.useState<string | null>(null)
  const formRef = React.useRef<HTMLDivElement | null>(null)
  const rows = list.data?.scenarios ?? []
  usePoll(rows.some((r) => r.state === "running" || r.state === "queued"), list.reload)

  async function remove(id: string) {
    setDeleting(id)
    try {
      await del(`admin/time/scenarios/${id}`)
      toast.success("Deleted. It was a throwaway copy; no real student changed.")
      if (sel === id) setSel(null)
      setCmp((c) => c.filter((x) => x !== id))
      list.reload()
    } catch (e) {
      toast.error((e as Error).message)
    } finally {
      setDeleting(null)
    }
  }

  return (
    <div className="flex flex-col gap-6">
      <PageHead href="/admin/time" line="Every run is on copies of the students and tagged Simulated. The students themselves are not changed." tag="Simulated" />
      <NewScenario formRef={formRef} onStarted={(id) => { setSel(id); list.reload(); toast.success("Started. Progress shows below.") }} />

      <Section title="Scenarios" hint="Five are kept; starting a sixth drops the oldest.">
        {list.error ? <ErrorState error={list.error} onRetry={list.reload} /> : !list.data ? <Loading step="Reading the scenarios…" rows={1} /> : rows.length === 0 ? (
          <p className="text-sm text-muted-foreground">{list.data.empty}</p>
        ) : (
          <>
            <TableBox label="Scenarios">
              <thead><tr>{["Compare", "Scenario", "State", "Behaviour", "Students", "Days", ""].map((h) => <th key={h} className={th}>{h}</th>)}</tr></thead>
              <tbody>
                {rows.map((r) => (
                  <tr key={r.id} className={sel === r.id ? "bg-muted/50" : ""}>
                    <td className={td}>
                      <input type="checkbox" className="size-5" aria-label={`Compare ${r.id}`} disabled={r.state !== "done" || (!cmp.includes(r.id) && cmp.length >= 2)}
                        checked={cmp.includes(r.id)} onChange={(e) => setCmp((c) => (e.target.checked ? [...c, r.id] : c.filter((x) => x !== r.id)))} />
                    </td>
                    <td className={`${td} font-medium`}>{r.id} <TagPill tag={r.tag} /></td>
                    <td className={`${td} min-w-40`}>
                      {STATE_WORD[r.state] ?? r.state}
                      {(r.state === "running" || r.state === "queued") && (
                        <div className="mt-1 h-1.5 w-28 overflow-hidden rounded-full bg-muted" role="progressbar" aria-label="Progress" aria-valuenow={Math.round(r.progress * 100)} aria-valuemin={0} aria-valuemax={100}>
                          <div className="h-full bg-foreground" style={{ width: `${Math.round(r.progress * 100)}%` }} />
                        </div>
                      )}
                      <span className="text-xs text-muted-foreground"> day {r.day} of {r.days}</span>
                    </td>
                    <td className={td}>{r.persona_name}</td>
                    <td className={td}>{r.students.count}</td>
                    <td className={td}>{r.days}</td>
                    <td className={`${td} whitespace-nowrap`}>
                      <Button size="sm" variant="ghost" onClick={() => { setSel(r.id); setShowCmp(false) }}>Open</Button>
                      <Button size="sm" variant="ghost" disabled={deleting === r.id} onClick={() => remove(r.id)} aria-label={`Delete ${r.id}`}>
                        {deleting === r.id ? <Spinner data-icon="inline-start" /> : <Trash2Icon data-icon="inline-start" />}Delete
                      </Button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </TableBox>
            <div className="flex flex-wrap items-center gap-3">
              <Button size="sm" variant="outline" disabled={cmp.length !== 2} onClick={() => setShowCmp(true)}>Compare the two ticked</Button>
              <span className="text-xs text-muted-foreground">Tick two finished scenarios. Deleting asks no questions: each is a throwaway copy.</span>
            </div>
          </>
        )}
      </Section>

      {showCmp && cmp.length === 2 && <ComparePanel a={cmp[0]} b={cmp[1]} onClose={() => setShowCmp(false)} />}
      {sel && rows.some((r) => r.id === sel) && (
        <ScenarioPanel id={sel} onDeleted={() => { setSel(null); list.reload() }} onRun={() => formRef.current?.scrollIntoView({ behavior: "smooth" })} />
      )}
    </div>
  )
}
