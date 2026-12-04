"use client"

import * as React from "react"

import { Badge } from "@/components/ui/badge"
import { Button } from "@/components/ui/button"
import { Spinner } from "@/components/ui/spinner"
import { ErrorState, Loading } from "@/components/funda/states"
import { Empty, Section, msgOf } from "@/components/admin/a-shared"
import { clock } from "@/lib/admin-a"
import { api } from "@/lib/api"
import { useApi } from "@/lib/use-api"

type ToolCall = {
  name: string
  args: unknown
  result: unknown
  ok: boolean
  error?: string | null
  ms: number
}
type ModelCall = {
  id: string
  call_type: string
  model: string
  ok: boolean
  error?: string | null
  cached?: boolean
  fake?: boolean
  latency_ms: number
  input_tokens: number
  output_tokens: number
  reasoning_tokens?: number
  cost_usd: number
}
type Source = {
  label?: string
  pages?: (number | string)[]
  note?: string
  page?: number | string | null
  [k: string]: unknown
}
export type Turn = {
  id: string
  turn_id: string
  at: string
  asked: string
  answer: string
  intent?: string | null
  source?: string | null
  latency_ms?: number
  cites: unknown[]
  sources: Source[]
  memory_used: unknown[]
  checks: Record<string, unknown>
  tool_calls: ToolCall[]
  model_calls: ModelCall[]
  totals: {
    calls: number
    ms: number
    usd: number
    input_tokens: number
    output_tokens: number
  }
}
type TurnsPage = {
  student_id: string
  turns: Turn[]
  next_before: string | null
}
type CallDetail = {
  system?: string
  user?: string
  text?: string
  thinking?: string
  [k: string]: unknown
}

const PAGE = 20
const pretty = (v: unknown) =>
  typeof v === "string" ? v : JSON.stringify(v, null, 2)
const show = (v: unknown) => (typeof v === "string" ? v : JSON.stringify(v))

function Json({ label, value }: { label: string; value: unknown }) {
  return (
    <details className="text-xs">
      <summary className="cursor-pointer text-muted-foreground select-none">
        {label}
      </summary>
      <pre className="mt-1 max-h-60 overflow-auto rounded-md bg-muted p-2 whitespace-pre-wrap">
        {pretty(value)}
      </pre>
    </details>
  )
}

function ToolRow({ t }: { t: ToolCall }) {
  return (
    <li className="flex flex-col gap-1 rounded-md border p-2 text-sm">
      <div className="flex flex-wrap items-center gap-2">
        <span className="font-medium">{t.name}</span>
        <Badge variant="outline">{t.ok ? "Worked" : "Failed"}</Badge>
        <span className="text-xs text-muted-foreground tabular-nums">
          {Math.round(t.ms)} ms
        </span>
      </div>
      {t.error && <p className="text-xs text-destructive">{t.error}</p>}
      <Json label="What it was given" value={t.args} />
      <Json label="What it returned" value={t.result} />
    </li>
  )
}

function CallRow({
  sid,
  turnId,
  c,
}: {
  sid: string
  turnId: string
  c: ModelCall
}) {
  const [open, setOpen] = React.useState(false)
  const [busy, setBusy] = React.useState(false)
  const [err, setErr] = React.useState<string | null>(null)
  const [d, setD] = React.useState<CallDetail | null>(null)
  async function load() {
    if (d) {
      setOpen(!open)
      return
    }
    setBusy(true)
    setErr(null)
    try {
      setD(
        await api<CallDetail>(
          `admin/students/${sid}/turns/${turnId}/calls/${c.id}`
        )
      )
      setOpen(true)
    } catch (e) {
      setErr(msgOf(e))
    } finally {
      setBusy(false)
    }
  }
  const full = d
    ? [
        `SYSTEM\n${d.system ?? ""}`,
        `MESSAGES\n${d.user ?? ""}`,
        d.thinking ? `THINKING\n${d.thinking}` : "",
        `ANSWER\n${d.text ?? ""}`,
      ]
        .filter(Boolean)
        .join("\n\n")
    : ""
  return (
    <li className="flex flex-col gap-1.5 rounded-md border p-2 text-sm">
      <div className="flex flex-wrap items-center gap-x-3 gap-y-1">
        <span className="font-medium">{c.call_type}</span>
        <span className="text-xs text-muted-foreground">{c.model}</span>
        {!c.ok && <Badge variant="outline">Failed</Badge>}
        {c.cached && <Badge variant="outline">Cached</Badge>}
        {c.fake && <Badge variant="outline">Fake</Badge>}
        <span className="text-xs text-muted-foreground tabular-nums">
          {Math.round(c.latency_ms)} ms · {c.input_tokens} in, {c.output_tokens}{" "}
          out
          {c.reasoning_tokens ? `, ${c.reasoning_tokens} thinking` : ""} · $
          {c.cost_usd.toFixed(4)}
        </span>
        <Button
          variant="outline"
          size="sm"
          className="ml-auto"
          onClick={load}
          disabled={busy}
        >
          {busy && <Spinner data-icon="inline-start" />}
          {open ? "Hide full prompt" : "Show full prompt"}
        </Button>
      </div>
      {c.error && <p className="text-xs text-destructive">{c.error}</p>}
      {err && (
        <p role="alert" className="text-xs text-destructive">
          {err}
        </p>
      )}
      {open && d && (
        <pre className="max-h-96 overflow-auto rounded-md bg-muted p-2 text-xs whitespace-pre-wrap">
          {full}
        </pre>
      )}
    </li>
  )
}

function TurnCard({ sid, t }: { sid: string; t: Turn }) {
  const checks = Object.entries(t.checks ?? {})
  return (
    <li className="flex flex-col gap-3 rounded-lg border p-3">
      <div className="flex flex-col gap-1">
        <div className="flex flex-wrap items-baseline gap-x-2 text-xs text-muted-foreground">
          <span>{clock(t.at)}</span>
          {t.intent && <span>{t.intent}</span>}
          {t.source && <span>{t.source}</span>}
        </div>
        <p className="text-sm font-medium">{t.asked}</p>
        <p className="line-clamp-3 text-sm text-muted-foreground">{t.answer}</p>
      </div>
      {t.tool_calls.length > 0 && (
        <div className="flex flex-col gap-1.5">
          <h4 className="text-xs font-medium">Tools</h4>
          <ul className="flex flex-col gap-1.5">
            {t.tool_calls.map((x, i) => (
              <ToolRow key={i} t={x} />
            ))}
          </ul>
        </div>
      )}
      <div className="flex flex-col gap-1">
        <h4 className="text-xs font-medium">Notes used</h4>
        {t.cites.length === 0 && t.sources.length === 0 ? (
          <p className="text-xs text-muted-foreground">No notes used.</p>
        ) : (
          <ul className="ml-4 flex list-disc flex-col gap-0.5 text-xs text-muted-foreground">
            {t.cites.map((c, i) => (
              <li key={"c" + i}>{show(c)}</li>
            ))}
            {t.sources.map((s, i) => (
              <li key={"s" + i}>
                {s.label ?? s.note ?? show(s)}
                {s.pages && s.pages.length
                  ? `, page ${s.pages.join(", ")}`
                  : s.page != null
                    ? `, page ${s.page}`
                    : ""}
              </li>
            ))}
          </ul>
        )}
      </div>
      {t.memory_used.length > 0 && (
        <div className="flex flex-col gap-1">
          <h4 className="text-xs font-medium">Memory</h4>
          <ul className="ml-4 flex list-disc flex-col gap-0.5 text-xs text-muted-foreground">
            {t.memory_used.map((m, i) => (
              <li key={i}>{show(m)}</li>
            ))}
          </ul>
        </div>
      )}
      <div className="flex flex-col gap-1">
        <h4 className="text-xs font-medium">Checks</h4>
        {checks.length === 0 ? (
          <p className="text-xs text-muted-foreground">Every check passed.</p>
        ) : (
          <ul className="flex flex-col gap-0.5 text-xs">
            {checks.map(([k, v]) => (
              <li key={k}>
                <span className="font-medium">{k}</span>:{" "}
                <span className="text-muted-foreground">{show(v)}</span>
              </li>
            ))}
          </ul>
        )}
      </div>
      <div className="flex flex-col gap-1.5">
        <h4 className="text-xs font-medium">Model calls</h4>
        {t.model_calls.length === 0 ? (
          <p className="text-xs text-muted-foreground">
            No model calls on this turn.
          </p>
        ) : (
          <ul className="flex flex-col gap-1.5">
            {t.model_calls.map((c) => (
              <CallRow key={c.id} sid={sid} turnId={t.turn_id} c={c} />
            ))}
          </ul>
        )}
        <p className="text-xs text-muted-foreground tabular-nums">
          Total: {t.totals.calls} calls, {Math.round(t.totals.ms)} ms,{" "}
          {t.totals.input_tokens} in, {t.totals.output_tokens} out, $
          {t.totals.usd.toFixed(4)}
        </p>
      </div>
    </li>
  )
}

export function TurnsTab({ sid }: { sid: string }) {
  const first = useApi<TurnsPage>(`admin/students/${sid}/turns?limit=${PAGE}`)
  const [older, setOlder] = React.useState<Turn[]>([])
  const [next, setNext] = React.useState<string | null | undefined>(undefined)
  const [busy, setBusy] = React.useState(false)
  const [err, setErr] = React.useState<string | null>(null)

  async function more(before: string) {
    setBusy(true)
    setErr(null)
    try {
      const r = await api<TurnsPage>(
        `admin/students/${sid}/turns?limit=${PAGE}&before=${encodeURIComponent(before)}`
      )
      setOlder((p) => [...p, ...r.turns])
      setNext(r.next_before)
    } catch (e) {
      setErr(msgOf(e))
    } finally {
      setBusy(false)
    }
  }

  if (first.error)
    return <ErrorState error={first.error} onRetry={first.reload} />
  if (!first.data) return <Loading step="Reading the tutor turns…" />
  const turns = [...first.data.turns, ...older]
  const cursor = next === undefined ? first.data.next_before : next
  return (
    <div className="funda-admin">
      <Section
        title="Tutor turns, newest first"
        hint="Each card is one question: what it used, what it checked and what the model was sent."
      >
        {turns.length === 0 ? (
          <Empty>No tutor turns on record for this student.</Empty>
        ) : (
          <ol className="flex flex-col gap-3">
            {turns.map((t) => (
              <TurnCard key={t.id} sid={sid} t={t} />
            ))}
          </ol>
        )}
        {err && (
          <p role="alert" className="text-sm text-destructive">
            {err}
          </p>
        )}
        {cursor && (
          <Button
            variant="outline"
            className="self-start"
            onClick={() => more(cursor)}
            disabled={busy}
          >
            {busy && <Spinner data-icon="inline-start" />}
            Load older
          </Button>
        )}
      </Section>
    </div>
  )
}
