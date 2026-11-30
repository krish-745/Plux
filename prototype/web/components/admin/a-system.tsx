"use client"

import * as React from "react"
import Link from "next/link"
import { DatabaseIcon, RotateCcwIcon } from "lucide-react"
import { toast } from "sonner"

import { Badge } from "@/components/ui/badge"
import { Button } from "@/components/ui/button"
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
import { Spinner } from "@/components/ui/spinner"
import { ErrorState, Loading } from "@/components/funda/states"
import { StatTile } from "@/components/admin/charts"
import { SpeechModels } from "@/components/admin/a-speech-models"
import {
  Empty,
  PageHead,
  Section,
  TableBox,
  th,
  td,
} from "@/components/admin/a-shared"
import type { FullStatus } from "@/lib/admin-a"
import { dayLabel, post } from "@/lib/api"
import { refreshAll, useApi } from "@/lib/use-api"

const sum = (o: Record<string, number> | undefined) =>
  Object.values(o ?? {}).reduce((a, b) => a + b, 0)

export function SystemView() {
  const { data, error, reload } = useApi<FullStatus>("admin/status")
  const [busy, setBusy] = React.useState(false)
  async function reset() {
    setBusy(true)
    try {
      await post("admin/reset")
      toast.success("Back to the seed.")
      refreshAll()
    } catch (e) {
      toast.error(e instanceof Error ? e.message : "Reset failed.")
    } finally {
      setBusy(false)
    }
  }
  if (error) return <ErrorState error={error} onRetry={reload} />
  if (!data) return <Loading step="Checking the model and the data…" />
  const pf = data.llm.preflight
  const door = data.llm.door
  return (
    <>
      <PageHead
        title="System"
        line="The model, the data, and the reset. Plans and grades never wait on the model."
      />
      <Section
        title="The model"
        hint={
          data.llm.model
            ? undefined
            : "No model is set; every explanation and reply uses wording built from the plan itself."
        }
      >
        <p className="flex flex-wrap items-center gap-2 text-sm">
          {door?.fake ? null : pf?.ok ? (
            <Badge>Answering</Badge>
          ) : (
            <Badge variant="destructive">
              {data.llm.model ? "Not answering" : "Off"}
            </Badge>
          )}
          <span className="font-mono text-xs break-all">
            {data.llm.model || "none set"}
          </span>
          {pf?.ms !== undefined && (
            <span className="text-xs text-muted-foreground tabular-nums">
              check took {pf.ms} ms
            </span>
          )}
          {pf?.error && (
            <span className="text-xs text-destructive">{pf.error}</span>
          )}
          {door?.fake && (
            <Badge variant="outline">offline stand-in (LLM_FAKE)</Badge>
          )}
        </p>
        <div className="grid grid-cols-2 gap-3 md:grid-cols-4">
          <StatTile label="Calls" value={String(sum(data.llm.calls))} />
          <StatTile
            label="Fell back"
            value={String(sum(data.llm.fallbacks))}
            sub="used the wording built from the plan"
          />
          <StatTile
            label="Typical reply"
            value={
              data.llm.latency_p50_ms
                ? `${data.llm.latency_p50_ms} ms`
                : "not recorded"
            }
            sub="median"
          />
          <StatTile
            label="Real calls today"
            value={
              door?.real_calls_today === undefined
                ? "not recorded"
                : String(door.real_calls_today)
            }
            sub={door?.daily_cap ? `daily cap ${door.daily_cap}` : undefined}
          />
        </div>
        <p className="text-xs text-muted-foreground">
          Explanations:{" "}
          {Object.entries(data.explanations)
            .map(([k, v]) => `${v} ${k === "llm" ? "worded by the model" : k}`)
            .join(", ") || "none yet"}
          . Cost and speed by call type are on{" "}
          <Link className="underline" href="/admin/cost">
            Cost and speed
          </Link>
          .
        </p>
        {data.tracing && (
          <p className="text-xs text-muted-foreground">
            Tracing is {data.tracing.on ? "on" : "off"}: {data.tracing.why}
          </p>
        )}
      </Section>

      <SpeechModels />

      <Section
        title="Students"
        hint="Each student's own clock and plan version."
      >
        <TableBox>
          <thead>
            <tr>
              <th className={th}>Student</th>
              <th className={th}>Day</th>
              <th className={th}>Plan version</th>
            </tr>
          </thead>
          <tbody className="tabular-nums">
            {data.students.map((s) => (
              <tr key={s.id}>
                <td className={td}>
                  <Link
                    className="underline-offset-2 hover:underline"
                    href={`/admin/students/${s.id}`}
                  >
                    {s.id}
                  </Link>
                </td>
                <td className={td}>{dayLabel(s.day)}</td>
                <td className={td}>{s.version}</td>
              </tr>
            ))}
          </tbody>
        </TableBox>
      </Section>

      <Section
        title="Reported questions"
        hint="What students flagged. Answer keys in this build aren't all reviewed yet; fix one on Edit data."
      >
        {data.flags.length ? (
          <ul className="flex flex-col gap-2 text-sm">
            {data.flags.map((f, i) => (
              <li key={i} className="flex flex-wrap items-baseline gap-2">
                <Badge variant="outline">{f.reason.replaceAll("_", " ")}</Badge>
                <span className="font-mono text-xs">{f.question_id}</span>
                {f.note && (
                  <span className="text-muted-foreground">{f.note}</span>
                )}
              </li>
            ))}
          </ul>
        ) : (
          <Empty>No reports yet.</Empty>
        )}
      </Section>

      <Section
        title="Data"
        hint="Seed data, a reset, and a way to look inside."
      >
        <p className="text-sm text-muted-foreground">
          Reset puts every student back to their seed profile and first plan,
          and undoes catalogue edits. The database viewer (Adminer) runs beside
          the app; log in with server <span className="font-mono">db</span>,
          user and password <span className="font-mono">funda</span>.
        </p>
        <div className="flex flex-wrap gap-2">
          <Dialog>
            <DialogTrigger
              render={<Button variant="destructive" disabled={busy} />}
            >
              {busy ? (
                <Spinner data-icon="inline-start" />
              ) : (
                <RotateCcwIcon data-icon="inline-start" />
              )}
              Reset to seed
            </DialogTrigger>
            <DialogContent>
              <DialogHeader>
                <DialogTitle>Reset every student?</DialogTitle>
                <DialogDescription>
                  All answers, plan versions, conversations, memories and edits
                  go. The seed profiles and graph stay. This can&apos;t be
                  undone.
                </DialogDescription>
              </DialogHeader>
              <DialogFooter>
                <DialogClose render={<Button variant="outline" />}>
                  Cancel
                </DialogClose>
                <DialogClose
                  render={<Button variant="destructive" onClick={reset} />}
                >
                  Reset
                </DialogClose>
              </DialogFooter>
            </DialogContent>
          </Dialog>
          <Button
            variant="outline"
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
            Open the database viewer
          </Button>
        </div>
      </Section>
    </>
  )
}
