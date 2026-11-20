"use client"

import * as React from "react"
import { ArrowDownIcon, ArrowUpIcon, MinusIcon, PlayIcon, SparkleIcon } from "lucide-react"
import { toast } from "sonner"

import { Button } from "@/components/ui/button"
import { Spinner } from "@/components/ui/spinner"
import { ErrorState, Loading } from "@/components/funda/states"
import { PageHead, TableBox, usePoll, td, th } from "@/components/admin/b-common"
import { post } from "@/lib/api"
import { useApi } from "@/lib/use-api"
import type { CheckJob, CheckRow, Checks } from "@/lib/admin-b"

const MOVE = {
  up: { word: "Better", Icon: ArrowUpIcon },
  down: { word: "Worse", Icon: ArrowDownIcon },
  same: { word: "Same", Icon: MinusIcon },
  new: { word: "New, nothing to compare", Icon: SparkleIcon },
} as const

const show = (v: number | string | null) => (v === null ? "none" : typeof v === "number" ? v.toFixed(3) : v)
const statusWord = (s: string | null) =>
  s === "PASS" ? "Passed" : s === "FAIL" ? "Failed" : s === "SKIP" ? "Skipped" : s === "NOT_BUILT" ? "Not built yet" : s

function Row({ r, tol }: { r: CheckRow; tol: number }) {
  const m = MOVE[r.move]
  const now = r.value !== null ? r.value.toFixed(3) : (statusWord(r.status) ?? "none")
  const before = typeof r.last === "number" ? show(r.last) : statusWord(r.last) ?? "none"
  return (
    <tr>
      <td className={`${td} min-w-52 font-medium`}>
        {r.check}
        {r.note && <p className="text-xs font-normal text-muted-foreground">{r.note}</p>}
        {r.count !== undefined && <p className="text-xs font-normal text-muted-foreground">Over {r.count} questions</p>}
      </td>
      <td className={`${td} whitespace-nowrap`}>{now}</td>
      <td className={`${td} whitespace-nowrap`}>{r.last === null ? <span className="text-muted-foreground">No earlier green run</span> : before}</td>
      <td className={`${td} whitespace-nowrap`}>
        <span className={`inline-flex items-center gap-1.5 font-medium ${r.move === "down" ? "text-destructive" : ""}`}>
          <m.Icon aria-hidden className="size-4" />
          {m.word}
        </span>
      </td>
      <td className={`${td} whitespace-nowrap`}>
        {r.move === "same" || r.move === "new" ? "Not applicable" : r.past_tolerance ? "Past tolerance" : `Within ${tol}`}
      </td>
    </tr>
  )
}

function JobLine({ job }: { job: CheckJob }) {
  if (job.state === "running")
    return (
      <p className="flex items-center gap-2 text-sm" role="status">
        <Spinner /> Running the quick checks. No model and no outbound call; about a minute.
      </p>
    )
  if (job.state === "error")
    return (
      <p className="text-sm text-destructive" role="alert">
        The run could not start or finish: {job.error ?? "no reason given"}. If the eval harness isn&apos;t in this image
        (the Docker image leaves most of it out), run the checks from a full checkout.
      </p>
    )
  if (job.state === "done")
    return (
      <p className="text-sm" role="status">
        {job.exit === 0 ? "The last run finished." : `The last run finished with problems (exit code ${job.exit}). If the eval harness isn't in this image, this is why: run the checks from a full checkout.`}
      </p>
    )
  return null
}

export default function ChecksView() {
  const { data, error, reload } = useApi<Checks>("admin/checks")
  const [starting, setStarting] = React.useState(false)
  const running = data?.job?.state === "running"
  usePoll(running, reload) // only while the one job runs

  async function run() {
    setStarting(true)
    toast.info("Started. The quick checks take about a minute.")
    try {
      await post("admin/checks/run")
      reload()
    } catch (e) {
      toast.error((e as Error).message)
    } finally {
      setStarting(false)
    }
  }

  if (error) return <ErrorState error={error} onRetry={reload} />
  if (!data)
    return (
      <div className="flex flex-col gap-6">
        <PageHead href="/admin/checks" />
        <Loading step="Reading the last check run…" />
      </div>
    )
  return (
    <div className="flex flex-col gap-6">
      <PageHead href="/admin/checks" line={data.line} tag={data.tag} />
      <div className="flex flex-wrap items-center gap-3">
        <Button onClick={run} disabled={running || starting}>
          {running || starting ? <Spinner data-icon="inline-start" /> : <PlayIcon data-icon="inline-start" />}
          Run all
        </Button>
        <JobLine job={data.job} />
      </div>
      <p className="text-xs text-muted-foreground tabular-nums">
        {data.at ? `This run: ${data.at.slice(0, 16).replace("T", " ")}. ` : ""}
        {data.last_green_at ? `Compared with the last green run: ${data.last_green_at.slice(0, 16).replace("T", " ")}. ` : ""}
        A score counts as moved only past {data.tolerance}. {data.rows.length} checks, {data.students.count} simulated students.
      </p>
      {data.rows.length === 0 ? (
        <p className="text-sm text-muted-foreground">{data.empty ?? "No checks yet."}</p>
      ) : (
        <TableBox label="Checks against the last green run">
          <thead>
            <tr>
              <th className={th}>Check</th>
              <th className={th}>This run</th>
              <th className={th}>Last green run</th>
              <th className={th}>Moved</th>
              <th className={th}>Tolerance</th>
            </tr>
          </thead>
          <tbody>
            {data.rows.map((r) => (
              <Row key={r.check} r={r} tol={data.tolerance} />
            ))}
          </tbody>
        </TableBox>
      )}
    </div>
  )
}
