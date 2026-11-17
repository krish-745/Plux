"use client"

import * as React from "react"
import { TimerIcon } from "lucide-react"

import { Button } from "@/components/ui/button"
import { ErrorState, Loading } from "@/components/funda/states"
import { BarChart, fmt } from "@/components/admin/charts"
import {
  Empty,
  PageHead,
  Section,
  ShareBar,
  TableBox,
  th,
  td,
} from "@/components/admin/a-shared"
import { pctOf, secs, type OnboardingFunnel } from "@/lib/admin-a"
import { useApi } from "@/lib/use-api"

export function OnboardingView() {
  const { data, error, reload } = useApi<OnboardingFunnel>("admin/onboarding")
  const [open, setOpen] = React.useState<string | null>(null)
  if (error) return <ErrorState error={error} onRetry={reload} />
  if (!data) return <Loading step="Counting who got through onboarding…" />
  const slow = data.slowest
  function openSlowest() {
    if (!slow) return
    setOpen(slow.step)
    document
      .getElementById(`step-${slow.step}`)
      ?.scrollIntoView({ behavior: "smooth", block: "center" })
  }
  return (
    <>
      <PageHead
        title="Onboarding"
        line={data.line}
        tag={data.tag}
        count={data.students.count}
      />
      <Section
        title="How far students got"
        hint="Each bar: students who reached the step, of everyone who started."
      >
        {data.funnel.length === 0 ? (
          <Empty>No one has onboarded yet.</Empty>
        ) : (
          <BarChart
            bars={data.funnel.map((f) => ({
              label: f.label,
              value: f.share ?? 0,
              note: `${f.reached} of ${f.of}`,
            }))}
            format={fmt.pct}
            max={1}
          />
        )}
        {slow && (
          <div className="flex flex-wrap items-center gap-3 rounded-lg bg-muted/60 p-3 text-sm">
            <TimerIcon className="size-4" aria-hidden />
            <span>
              Slowest step: <span className="font-medium">{slow.label}</span>,
              median {secs(slow.median_seconds)}
              {slow.left_here > 0 ? `, ${slow.left_here} left here` : ""}.
            </span>
            <Button size="sm" variant="outline" onClick={openSlowest}>
              Open the slowest step
            </Button>
          </div>
        )}
      </Section>
      <Section
        title="Step by step"
        hint="Simulated time comes from seed students; real session time from people who used the app."
      >
        <ol className="flex flex-col gap-2">
          {data.funnel.map((f) => (
            <li key={f.step} id={`step-${f.step}`} className="scroll-mt-24">
              <details
                open={open === f.step}
                className="rounded-lg border p-3 text-sm"
                onToggle={(e) =>
                  e.currentTarget.open
                    ? setOpen(f.step)
                    : open === f.step && setOpen(null)
                }
              >
                <summary className="flex cursor-pointer flex-wrap items-center gap-x-3 gap-y-1 select-none">
                  <span className="font-medium">{f.label}</span>
                  <span className="text-xs text-muted-foreground tabular-nums">
                    {f.reached} of {f.of} ({pctOf(f.share)})
                  </span>
                  {slow?.step === f.step && (
                    <span className="text-xs font-medium">slowest</span>
                  )}
                </summary>
                <dl className="mt-2 grid grid-cols-2 gap-2 text-xs tabular-nums sm:grid-cols-4">
                  <div>
                    <dt className="text-muted-foreground">Left at this step</dt>
                    <dd>{f.left_here}</dd>
                  </div>
                  <div>
                    <dt className="text-muted-foreground">Median time</dt>
                    <dd>
                      {secs(f.median_seconds)}{" "}
                      <span className="text-muted-foreground">
                        ({f.seconds_count} timed)
                      </span>
                    </dd>
                  </div>
                  <div>
                    <dt className="text-muted-foreground">
                      Real session median
                    </dt>
                    <dd>
                      {secs(f.session_median_seconds)}{" "}
                      <span className="text-muted-foreground">
                        ({f.session_count} sessions)
                      </span>
                    </dd>
                  </div>
                  <div>
                    <dt className="text-muted-foreground">Data</dt>
                    <dd>{f.tag}</dd>
                  </div>
                </dl>
              </details>
            </li>
          ))}
        </ol>
      </Section>
      <Section
        title="What they said against what the check showed"
        hint={`By area: the level students claimed, and how they did on the check questions (${data.questions.asked} asked across ${data.questions.of_students} students).`}
      >
        {data.said_vs_tested.length === 0 ? (
          <Empty>No check questions answered yet.</Empty>
        ) : (
          <TableBox>
            <thead>
              <tr>
                <th className={th}>Area</th>
                <th className={th}>Said (avg)</th>
                <th className={th}>Asked</th>
                <th className={th}>Right</th>
                <th className={th}>Don&apos;t know</th>
                <th className={th + " min-w-40"}>Right share</th>
              </tr>
            </thead>
            <tbody className="tabular-nums">
              {data.said_vs_tested.map((r) => (
                <tr key={r.area}>
                  <td className={td}>{r.name}</td>
                  <td className={td}>
                    {r.said === null ? "not recorded" : pctOf(r.said)}
                  </td>
                  <td className={td}>{r.asked}</td>
                  <td className={td}>{r.right}</td>
                  <td className={td}>{r.dont_know}</td>
                  <td className={td}>
                    <div className="flex items-center gap-2">
                      <ShareBar share={r.right_share} className="flex-1" />
                      <span className="w-10 text-right text-xs">
                        {pctOf(r.right_share)}
                      </span>
                    </div>
                  </td>
                </tr>
              ))}
            </tbody>
          </TableBox>
        )}
      </Section>
    </>
  )
}
