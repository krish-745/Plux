"use client"

import * as React from "react"
import { PlayIcon } from "lucide-react"
import { toast } from "sonner"

import { Button } from "@/components/ui/button"
import { Spinner } from "@/components/ui/spinner"
import { ErrorState, Loading } from "@/components/funda/states"
import { PageHead, TableBox, TagPill, VerdictLabel, td, th, type Verdict } from "@/components/admin/b-common"
import { post } from "@/lib/api"
import { useApi } from "@/lib/use-api"
import type { SituationRow, Situations } from "@/lib/admin-b"

const WORD: Record<string, [Verdict, string]> = {
  pass: ["pass", "Passed"],
  fail: ["fail", "Failed"],
  not_checked: ["unchecked", "Not checked"],
  not_run: ["pending", "Not run yet"],
  needs_simulator: ["unchecked", "Needs the simulator"],
}

export default function SituationsView() {
  const { data, error, reload } = useApi<Situations>("admin/situations")
  const [results, setResults] = React.useState<Record<string, SituationRow>>({})
  const [busy, setBusy] = React.useState<Set<string>>(new Set())

  async function runOne(id: string, quiet = false) {
    setBusy((b) => new Set(b).add(id))
    if (!quiet) toast.info("Running on a simulated copy…")
    try {
      const r = await post<SituationRow>(`admin/situations/${id}/run`)
      setResults((m) => ({ ...m, [id]: r }))
    } catch (e) {
      toast.error((e as Error).message)
    } finally {
      setBusy((b) => {
        const n = new Set(b)
        n.delete(id)
        return n
      })
    }
  }
  async function runAll() {
    toast.info("Running every runnable situation, one after another.")
    for (const r of data?.rows ?? []) if (r.runnable) await runOne(r.id, true)
    toast.success("Run all finished.")
  }

  if (error) return <ErrorState error={error} onRetry={reload} />
  if (!data)
    return (
      <div className="flex flex-col gap-6">
        <PageHead href="/admin/situations" />
        <Loading step="Reading the situations…" />
      </div>
    )
  const runnable = data.rows.filter((r) => r.runnable).length
  return (
    <div className="flex flex-col gap-6">
      <PageHead href="/admin/situations" line={data.line} tag={data.tag} />
      <div className="flex flex-wrap items-center gap-3">
        <Button onClick={runAll} disabled={busy.size > 0 || !runnable}>
          {busy.size > 0 ? <Spinner data-icon="inline-start" /> : <PlayIcon data-icon="inline-start" />}
          Run all
        </Button>
        <p className="text-xs text-muted-foreground tabular-nums">
          {runnable} of {data.rows.length} can run. Each runs on a copy; the student is not changed. 1 student per run, Simulated.
        </p>
      </div>
      {data.rows.length === 0 ? (
        <p className="text-sm text-muted-foreground">No situations are defined yet.</p>
      ) : (
        <TableBox label="Situations">
          <thead>
            <tr>
              <th className={th}>Situation</th>
              <th className={th}>Expected</th>
              <th className={th}>Seen</th>
              <th className={th}>Result</th>
              <th className={th}>Run</th>
            </tr>
          </thead>
          <tbody>
            {data.rows.map((base) => {
              const r = results[base.id] ?? base
              const [v, word] = WORD[r.result] ?? ["unchecked", r.result]
              const on = busy.has(r.id)
              return (
                <tr key={r.id}>
                  <td className={`${td} min-w-40 font-medium`}>{r.name}</td>
                  <td className={`${td} min-w-56`}>
                    <p>{r.expected}</p>
                    <p className="text-xs text-muted-foreground">Passes when: {r.grader}</p>
                  </td>
                  <td className={`${td} min-w-48`}>
                    {r.seen ?? <span className="text-muted-foreground">Nothing yet</span>}
                    {r.student && r.tag && (
                      <p className="mt-1 flex items-center gap-1 text-xs text-muted-foreground">
                        <TagPill tag={r.tag} /> {r.student}, 1 student
                      </p>
                    )}
                  </td>
                  <td className={`${td} whitespace-nowrap`}>
                    <VerdictLabel v={v} word={word} />
                  </td>
                  <td className={td}>
                    {r.runnable ? (
                      <Button size="sm" variant="outline" disabled={on || busy.size > 0} onClick={() => runOne(r.id)}>
                        {on && <Spinner data-icon="inline-start" />}
                        {on ? "Running" : "Run"}
                      </Button>
                    ) : (
                      <span className="text-xs text-muted-foreground">Can&apos;t run yet</span>
                    )}
                  </td>
                </tr>
              )
            })}
          </tbody>
        </TableBox>
      )}
    </div>
  )
}
