"use client"

import * as React from "react"

import { ErrorState, Loading } from "@/components/funda/states"
import { BarChart, StatTile, fmt } from "@/components/admin/charts"
import { PageHead, Section, TableBox, td, th } from "@/components/admin/b-common"
import { useApi } from "@/lib/use-api"
import type { Cost, Share } from "@/lib/admin-b"

const usd = (v: number) => fmt.usd(v)
const share = (s: Share) => (s.share === null ? `0 of ${s.of}` : `${fmt.pct(s.share)} (${s.n} of ${s.of})`)
const ms = (v: number | null) => (v === null ? "none" : fmt.ms(v))

function Flat({ obj }: { obj: unknown }) {
  if (obj === null || obj === undefined) return null
  if (typeof obj !== "object") return <>{String(obj)}</>
  return (
    <dl className="grid grid-cols-[auto_1fr] gap-x-3 gap-y-1 text-xs">
      {Object.entries(obj as Record<string, unknown>).map(([k, v]) => (
        <React.Fragment key={k}>
          <dt className="text-muted-foreground">{k.replaceAll("_", " ")}</dt>
          <dd className="min-w-0 break-words tabular-nums">{typeof v === "object" && v !== null ? JSON.stringify(v) : String(v)}</dd>
        </React.Fragment>
      ))}
    </dl>
  )
}

export default function CostView() {
  const [dpw, setDpw] = React.useState(4)
  const { data, error, reload } = useApi<Cost>(`admin/cost?days_per_week=${dpw}`)

  if (error) return <ErrorState error={error} onRetry={reload} />
  if (!data)
    return (
      <div className="flex flex-col gap-6">
        <PageHead href="/admin/cost" />
        <Loading step="Adding up model calls and timings…" />
      </div>
    )
  const c = data.calls
  const p = data.projection
  const bars = data.by_route
    .filter((r) => r.p95_ms !== null)
    .slice(0, 12)
    .map((r) => ({
      label: `${r.method} ${r.route}`,
      value: r.p95_ms as number,
      note: `${r.requests} requests; ${share(r.no_model)} made no model call`,
    }))
  const q = data.quality.side_questions
  return (
    <div className="flex flex-col gap-6">
      <PageHead href="/admin/cost" line={data.line} tag={data.tag} />
      {data.empty && <p className="rounded-md bg-muted p-3 text-sm">{data.empty}</p>}

      <div className="grid grid-cols-2 gap-3 md:grid-cols-3 xl:grid-cols-5">
        <StatTile label="Model calls" value={fmt.int(c.count)} sub={`${c.real} real, ${c.cached} cached, ${c.fake} fake`} tag="Session" />
        <StatTile
          label="Cost, priced calls"
          value={c.priced_calls ? usd(c.cost_usd) : "No priced calls"}
          sub={`${c.priced_calls} priced real call${c.priced_calls === 1 ? "" : "s"}`}
          tag="Session"
        />
        <StatTile
          label="Calls with no price"
          value={fmt.int(c.unpriced_calls)}
          sub={c.unpriced_calls ? "Not in the cost figure; the price list doesn't know this model" : "Every real call has a price"}
          tag="Session"
        />
        <StatTile label="Call errors" value={share(c.errors)} sub={`of ${c.count} calls`} tag="Session" />
        <StatTile
          label="Made no model call"
          value={data.requests.no_model.share === null ? "none yet" : fmt.pct(data.requests.no_model.share)}
          sub={`${data.requests.no_model.n} of ${data.requests.no_model.of} timed requests (the deterministic share)`}
          tag="Session"
        />
      </div>

      <Section title="Projected cost per active student per week">
        <div className="flex flex-wrap items-end gap-x-6 gap-y-3">
          <p className="font-heading text-3xl tabular-nums">
            {p.usd_per_active_student_per_week === null ? "Not known yet" : usd(p.usd_per_active_student_per_week)}
          </p>
          <div className="flex flex-col gap-1">
            <label htmlFor="dpw" className="text-sm font-medium">Days a student is active per week</label>
            <select id="dpw" value={dpw} onChange={(e) => setDpw(Number(e.target.value))} className="h-9 w-24 rounded-lg border border-input bg-transparent px-2 text-sm">
              {[1, 2, 3, 4, 5, 6, 7].map((n) => (
                <option key={n} value={n}>{n}</option>
              ))}
            </select>
          </div>
        </div>
        {p.why_none && <p className="text-sm text-muted-foreground">Why: {p.why_none}.</p>}
        {p.note && <p className="text-sm text-muted-foreground">{p.note}.</p>}
        {!p.complete && p.usd_per_active_student_per_week !== null && <p className="text-sm">A lower bound: some calls have no price.</p>}
        <details className="text-sm">
          <summary className="cursor-pointer text-muted-foreground select-none hover:text-foreground">What this assumes</summary>
          <div className="mt-2"><Flat obj={p.assumptions} /></div>
        </details>
      </Section>

      <Section title="By call type" hint="Latency is real calls only; cached and fake calls are left out of it.">
        {data.by_call_type.length === 0 ? (
          <p className="text-sm text-muted-foreground">No model calls yet.</p>
        ) : (
          <TableBox label="Model calls by type">
            <thead>
              <tr>
                {["Call type", "Calls", "Latency p50", "Latency p95", "Tokens in / out", "Errors", "Fell back", "Cost", "No price"].map((h) => (
                  <th key={h} className={th}>{h}</th>
                ))}
              </tr>
            </thead>
            <tbody>
              {data.by_call_type.map((t) => (
                <tr key={t.call_type}>
                  <td className={`${td} font-medium`}>{t.call_type}</td>
                  <td className={td}>{t.calls}<span className="text-xs text-muted-foreground"> ({t.real} real)</span></td>
                  <td className={td}>{ms(t.latency_ms.p50)}<span className="text-xs text-muted-foreground"> n={t.latency_ms.n}</span></td>
                  <td className={td}>{ms(t.latency_ms.p95)}</td>
                  <td className={`${td} whitespace-nowrap`}>{fmt.int(t.tokens.in)} / {fmt.int(t.tokens.out)}</td>
                  <td className={`${td} whitespace-nowrap`}>{share(t.errors)}</td>
                  <td className={`${td} whitespace-nowrap`}>{share(t.fallbacks)}</td>
                  <td className={td}>{usd(t.cost_usd)}<span className="text-xs text-muted-foreground"> ({t.priced_calls})</span></td>
                  <td className={td}>{t.unpriced_calls}</td>
                </tr>
              ))}
            </tbody>
          </TableBox>
        )}
      </Section>

      <Section title="Speed by route" hint="The 95th percentile of total time per request, slowest first. The note on each bar gives its count and how many requests made no model call.">
        {bars.length === 0 ? (
          <p className="text-sm text-muted-foreground">No timed requests yet. Use the app, then come back.</p>
        ) : (
          <BarChart bars={bars} format={fmt.ms} title="p95 time per route" />
        )}
        {data.by_route.length > 0 && (
          <TableBox label="Routes">
            <thead>
              <tr>{["Route", "Requests", "p50", "p95", "No model call", "Server errors"].map((h) => <th key={h} className={th}>{h}</th>)}</tr>
            </thead>
            <tbody>
              {data.by_route.map((r) => (
                <tr key={`${r.method} ${r.route}`}>
                  <td className={`${td} font-mono text-xs`}>{r.method} {r.route}</td>
                  <td className={td}>{r.requests}</td>
                  <td className={td}>{ms(r.p50_ms)}</td>
                  <td className={td}>{ms(r.p95_ms)}</td>
                  <td className={`${td} whitespace-nowrap`}>{share(r.no_model)}</td>
                  <td className={td}>{r.server_errors}</td>
                </tr>
              ))}
            </tbody>
          </TableBox>
        )}
      </Section>

      <Section title="By student" hint="Calls made for a student. Simulated copies and calls with no student are counted below, not here.">
        {data.by_student.length === 0 ? (
          <p className="text-sm text-muted-foreground">No call is tied to a student yet.</p>
        ) : (
          <TableBox label="Cost by student">
            <thead>
              <tr>{["Student", "Kind", "Calls", "Real", "Cached", "Cost", "No price"].map((h) => <th key={h} className={th}>{h}</th>)}</tr>
            </thead>
            <tbody>
              {data.by_student.map((s) => (
                <tr key={s.student}>
                  <td className={`${td} font-medium`}>{s.student}</td>
                  <td className={td}>{s.tag}</td>
                  <td className={td}>{s.calls}</td>
                  <td className={td}>{s.real}</td>
                  <td className={td}>{s.cached}</td>
                  <td className={td}>{usd(s.cost_usd)}</td>
                  <td className={td}>{s.unpriced_calls}</td>
                </tr>
              ))}
            </tbody>
          </TableBox>
        )}
        <p className="text-xs text-muted-foreground tabular-nums">
          No student: {data.no_student.calls} calls, {usd(data.no_student.cost_usd)}. Simulated copies: {data.simulation_copies.calls} calls,{" "}
          {usd(data.simulation_copies.cost_usd)} ({data.simulation_copies.note}).
        </p>
      </Section>

      <Section title="Daily cap">
        {data.cap.daily_cap === null ? (
          <p className="text-sm text-muted-foreground">No model is set, so there is no cap to show.</p>
        ) : (
          <p className="text-sm tabular-nums">
            {data.cap.real_calls_today} of {data.cap.daily_cap} real calls used today; <strong>{data.cap.left} left</strong>.
            {data.cap.model && <span className="text-muted-foreground"> Model: {data.cap.model}.</span>}
          </p>
        )}
      </Section>

      <Section title="Is it answering well?" hint="Side questions: a question the student asks about a topic that is not in their plan.">
        {q.asked === 0 ? (
          <p className="text-sm text-muted-foreground">No side questions asked yet.</p>
        ) : (
          <div className="grid grid-cols-2 gap-3 md:grid-cols-4">
            <StatTile label="Asked" value={fmt.int(q.asked)} tag="Session" />
            <StatTile label="Answered with a source" value={fmt.int(q.answered_with_source)} sub={`of ${q.asked}`} tag="Session" />
            <StatTile label="Declined, no guess" value={fmt.int(q.declined)} sub={`of ${q.asked}`} tag="Session" />
            <StatTile label="Fell back" value={fmt.int(q.fell_back)} sub={`of ${q.asked}; ${q.from_model} from the model, ${q.template} template`} tag="Session" />
          </div>
        )}
        <p className="text-sm tabular-nums">
          {data.quality.fallbacks.count} model call{data.quality.fallbacks.count === 1 ? "" : "s"} fell back to a template
          {data.quality.fallbacks.by_reason.length > 0 &&
            `: ${data.quality.fallbacks.by_reason.map((f) => `${f.count} ${f.call_type} (${f.reason})`).join(", ")}`}
          .
        </p>
        {data.quality.e6 ? (
          <div className="flex flex-col gap-2 rounded-lg border p-3">
            <p className="text-sm font-medium">Latest side-question eval (E6)</p>
            <p className="text-xs text-muted-foreground">{data.quality.e6.file}{data.quality.e6.mode ? `, mode ${data.quality.e6.mode}` : ""}</p>
            <Flat obj={data.quality.e6.summary} />
          </div>
        ) : (
          <p className="text-sm text-muted-foreground">No E6 result file here. It is left out of the Docker image; run the eval from a full checkout.</p>
        )}
      </Section>
    </div>
  )
}
