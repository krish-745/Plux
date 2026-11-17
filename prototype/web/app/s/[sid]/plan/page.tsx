"use client"

import * as React from "react"
import Link from "next/link"
import { useRouter, useSearchParams } from "next/navigation"
import { ArrowRightIcon, CheckIcon, InfoIcon, LockIcon, SplitIcon, TargetIcon } from "lucide-react"

import { Alert, AlertDescription, AlertTitle } from "@/components/ui/alert"
import { Badge } from "@/components/ui/badge"
import { Button } from "@/components/ui/button"
import { Card, CardAction, CardContent, CardDescription, CardFooter, CardHeader, CardTitle } from "@/components/ui/card"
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
import { Empty, EmptyDescription, EmptyHeader, EmptyTitle } from "@/components/ui/empty"
import { Item, ItemActions, ItemContent, ItemDescription, ItemGroup, ItemTitle } from "@/components/ui/item"
import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/ui/tabs"
import { PathView } from "@/components/funda/path-view"
import { ToggleGroup, ToggleGroupItem } from "@/components/ui/toggle-group"
import { useRunAction } from "@/components/funda/actions"
import { ChangeCard } from "@/components/funda/change-card"
import { SourceChips } from "@/components/funda/source-chip"
import { StageBCard } from "@/components/funda/stage-b-card"
import { ErrorState, Loading } from "@/components/funda/states"
import { useDockContext, useStudent } from "@/components/funda/student-context"
import { pct, type Change, type Course, type Goal, type OptionRow, type SemesterPlan, type WeekPlan } from "@/lib/api"
import { useApi } from "@/lib/use-api"

function DropCourse({ c }: { c: Course }) {
  const run = useRunAction()
  const [busy, setBusy] = React.useState(false)
  if (c.compulsory) {
    return (
      <span className="flex items-center gap-1 text-xs text-muted-foreground">
        <LockIcon className="size-3.5" aria-hidden /> Compulsory
      </span>
    )
  }
  return (
    <Dialog>
      <DialogTrigger render={<Button variant="ghost" size="sm" />}>Drop</DialogTrigger>
      <DialogContent>
        <DialogHeader>
          <DialogTitle>
            Drop {c.code} {c.name}?
          </DialogTitle>
          <DialogDescription>
            The planner swaps in the best valid course for your goal and keeps your credit limits. You can see the
            change in History afterwards.
          </DialogDescription>
        </DialogHeader>
        <DialogFooter>
          <DialogClose render={<Button variant="outline" />}>Keep it</DialogClose>
          <DialogClose
            render={
              <Button
                disabled={busy}
                onClick={async () => {
                  setBusy(true)
                  await run({ type: "reject_course", label: "", payload: { code: c.code } })
                  setBusy(false)
                }}
              />
            }
          >
            Drop {c.code}
          </DialogClose>
        </DialogFooter>
      </DialogContent>
    </Dialog>
  )
}

function SemesterTab({ sid }: { sid: string }) {
  const { data, error, reload } = useApi<SemesterPlan>(`students/${sid}/plan/semester`)
  if (error) return <ErrorState error={error} onRetry={reload} />
  if (!data) return <Loading step="Laying out your semesters…" />
  const sems = data.semesters.filter((s) => s.courses.length)
  return (
    <div className="flex flex-col gap-4">
      {data.coverage.no_topic_map && (
        <Alert>
          <InfoIcon />
          <AlertTitle>This goal has no topic map yet</AlertTitle>
          <AlertDescription>
            So the plan keeps to your compulsory courses and leaves electives open. Switch goal to see a planned path.
          </AlertDescription>
        </Alert>
      )}
      {data.standing.level !== "ok" && (
        <Alert variant="destructive">
          <InfoIcon />
          <AlertTitle>Academic standing</AlertTitle>
          <AlertDescription>
            Your CPI is {data.standing.cpi}; the line is {data.standing.line}. The plan keeps the load lighter.
          </AlertDescription>
        </Alert>
      )}
      {sems.map((s) => (
        <Card key={s.semester} className={s.current ? "ring-2 ring-primary/25" : undefined}>
          <CardHeader>
            <CardTitle className="font-heading text-lg">Semester {s.semester}</CardTitle>
            <CardDescription className="num">
              {s.courses.length} courses · {s.credits} credits
            </CardDescription>
            {s.current && (
              <CardAction>
                <Badge>Now</Badge>
              </CardAction>
            )}
          </CardHeader>
          <CardContent>
            <ItemGroup className="gap-1">
              {s.courses.map((c) => (
                <Item key={c.code} size="sm" variant="muted">
                  <ItemContent>
                    <ItemTitle>
                      <span className="font-mono text-xs text-muted-foreground">{c.code}</span> {c.name}
                    </ItemTitle>
                    <ItemDescription className="line-clamp-1">
                      {c.type.replaceAll("_", " ")}
                      {c.credits !== null && <span className="num"> · {c.credits} credits</span>}
                      {c.feeds.length > 0 && ` · covers ${c.feeds.slice(0, 2).join(", ")}${c.feeds.length > 2 ? "…" : ""}`}
                    </ItemDescription>
                  </ItemContent>
                  <ItemActions>
                    <DropCourse c={c} />
                  </ItemActions>
                </Item>
              ))}
            </ItemGroup>
          </CardContent>
        </Card>
      ))}
    </div>
  )
}

function WeekTab({ sid }: { sid: string }) {
  const { data, error, reload } = useApi<WeekPlan>(`students/${sid}/plan/week`)
  if (error) return <ErrorState error={error} onRetry={reload} />
  if (!data) return <Loading step="Building this week…" />
  const done = data.blocks.filter((b) => b.done).length
  return (
    <div className="flex flex-col gap-4">
      <p className="num text-sm text-muted-foreground">
        {data.blocks.length} topics, about {Math.round(data.minutes / 60)} of your {Math.round(data.budget_minutes / 60)}{" "}
        hours. {done} done.
      </p>
      <ItemGroup className="gap-2">
        {data.blocks.map((b) => (
          <Item
            key={b.topic}
            variant="outline"
            render={b.assessed ? <Link href={`/s/${sid}/practise/${b.topic}`} /> : undefined}
          >
            <ItemContent>
              <ItemTitle>
                {b.done && <CheckIcon className="size-4 text-proof-proven" aria-label="done" />}
                {b.topic_name}
              </ItemTitle>
              <ItemDescription>
                {b.why}
                {b.assessed ? "" : " · reading only"}
              </ItemDescription>
              <SourceChips sources={b.sources?.filter((s) => s.kind === "note" || s.kind === "resource")} prefix="Read:" max={3} className="mt-1" />
            </ItemContent>
            <ItemActions>
              {b.done ? (
                <Badge variant="secondary">Done</Badge>
              ) : (
                <span className="num text-sm text-muted-foreground">{b.minutes} min</span>
              )}
              {b.assessed > 0 && <ArrowRightIcon className="size-4 text-muted-foreground" aria-hidden />}
            </ItemActions>
          </Item>
        ))}
      </ItemGroup>
      {data.no_material_count > 0 && (
        <p className="text-xs text-muted-foreground">
          {data.no_material_count.toLocaleString()} topics on your path have no questions or reading in the graph yet,
          so they aren&apos;t scheduled. None are made up to fill the gap.
        </p>
      )}
    </div>
  )
}

function HistoryTab({ sid }: { sid: string }) {
  const { data, error, reload } = useApi<Change[]>(`students/${sid}/history`)
  if (error) return <ErrorState error={error} onRetry={reload} />
  if (!data) return <Loading step="Reading the plan's history…" />
  if (!data.length)
    return (
      <Empty>
        <EmptyHeader>
          <EmptyTitle>No changes yet</EmptyTitle>
          <EmptyDescription>Every change to your plan shows here, with why.</EmptyDescription>
        </EmptyHeader>
      </Empty>
    )
  return (
    <ol className="flex flex-col gap-3">
      {data.map((c, i) => (
        <li key={c.version}>
          {/* The newest three ask the model for words; older ones keep the plan's own wording. */}
          <ChangeCard change={{ ...c, pending_words: i < 3 && c.pending_words }} />
        </li>
      ))}
    </ol>
  )
}

function GoalCard() {
  const { student } = useStudent()
  const goals = useApi<Goal[]>("goals")
  const run = useRunAction()
  const [pick, setPick] = React.useState<string>("")
  const mapped = goals.data?.filter((g) => g.mapped && g.id !== student?.goal_id) ?? []
  const unmapped = goals.data?.filter((g) => !g.mapped) ?? []
  return (
    <Card>
      <CardHeader>
        <CardDescription>Your goal</CardDescription>
        <CardTitle className="flex items-center gap-2 font-heading text-lg">
          <TargetIcon className="size-4" aria-hidden /> {student?.goal ?? "…"}
        </CardTitle>
      </CardHeader>
      <CardContent className="text-sm text-muted-foreground">
        Your goal picks which topics matter and how well you need them. Change it and the plan redraws; what
        you&apos;ve proven carries over.
      </CardContent>
      <CardFooter>
        <Dialog>
          <DialogTrigger render={<Button variant="outline" size="sm" />}>Switch goal</DialogTrigger>
          <DialogContent>
            <DialogHeader>
              <DialogTitle>Switch your goal</DialogTitle>
              <DialogDescription>
                Only goals with a topic map can be planned in this build. The rest are listed so you know they exist.
              </DialogDescription>
            </DialogHeader>
            <ToggleGroup
              orientation="vertical"
              variant="outline"
              value={pick ? [pick] : []}
              onValueChange={(v) => setPick(v[0] ?? "")}
              className="w-full"
            >
              {mapped.map((g) => (
                <ToggleGroupItem key={g.id} value={g.id} className="w-full justify-start">
                  {g.name}
                </ToggleGroupItem>
              ))}
              {unmapped.map((g) => (
                <ToggleGroupItem key={g.id} value={g.id} disabled className="w-full justify-between">
                  {g.name} <span className="text-xs">no topic map yet</span>
                </ToggleGroupItem>
              ))}
            </ToggleGroup>
            <DialogFooter>
              <DialogClose render={<Button variant="outline" />}>Keep my goal</DialogClose>
              <DialogClose
                render={
                  <Button
                    disabled={!pick}
                    onClick={() => run({ type: "change_goal", label: "", payload: { goal_id: pick } })}
                  />
                }
              >
                Switch and re-plan
              </DialogClose>
            </DialogFooter>
          </DialogContent>
        </Dialog>
      </CardFooter>
    </Card>
  )
}

function OptionsCard({ sid }: { sid: string }) {
  const { data } = useApi<Record<string, OptionRow & { name?: string }>>(`students/${sid}/options`)
  const goals = useApi<Goal[]>("goals")
  const run = useRunAction()
  const rows = Object.entries(data ?? {}).sort((a, b) => a[1].p_reach - b[1].p_reach)
  if (!rows.length) return null
  const [topic, o] = rows[0]
  const gname = (id: string) => goals.data?.find((g) => g.id === id)?.name ?? id
  const name = o.name ?? topic
  return (
    <Card className="ring-2 ring-proof-practising/30">
      <CardHeader>
        <CardDescription className="flex items-center gap-1.5">
          <SplitIcon className="size-4" aria-hidden /> Your goal and your answers disagree
        </CardDescription>
        <CardTitle className="font-heading text-lg">{name}</CardTitle>
      </CardHeader>
      <CardContent className="flex flex-col gap-3 text-sm">
        <p>
          {gname(o.goal)} needs this at <span className="num">{o.required.toFixed(2)}</span>. After{" "}
          <span className="num">{o.n}</span> checks your estimate is <span className="num">{o.mean.toFixed(2)}</span>{" "}
          (90% range <span className="num">{o.ci_90[0].toFixed(2)}–{o.ci_90[1].toFixed(2)}</span>), so the chance of
          getting there is about <span className="num">{pct(o.p_reach)}</span>.
        </p>
        <div className="grid gap-2">
          <div className="rounded-lg border p-3">
            <p className="font-medium">A. Close the gap</p>
            <p className="text-muted-foreground">
              About <span className="num">{o.A_close_gap.path_minutes}</span> minutes of material, aiming for{" "}
              {o.A_close_gap.target_level}.
            </p>
          </div>
          {o.B_pivot?.goal && (
            <div className="rounded-lg border p-3">
              <p className="font-medium">B. Switch to {gname(o.B_pivot.goal)}</p>
              <p className="text-muted-foreground">
                {o.B_pivot.still_needs_topic ? "It needs this topic too, " : "It doesn't need this topic; "}
                evidence fit <span className="num">{o.B_pivot.fit.fit.toFixed(2)}</span> against{" "}
                <span className="num">{o.B_pivot.current_fit.fit.toFixed(2)}</span> now.
              </p>
            </div>
          )}
        </div>
        <p className="text-xs text-muted-foreground">Nothing changes until you choose.</p>
      </CardContent>
      <CardFooter className="flex flex-wrap gap-2">
        <Button size="sm" onClick={() => run({ type: "choose_option", label: "", payload: { choice: "A", topic } })}>
          Choose A
        </Button>
        {o.B_pivot?.goal && (
          <Button
            size="sm"
            variant="outline"
            onClick={() => run({ type: "choose_option", label: "", payload: { choice: "B", topic } })}
          >
            Choose B
          </Button>
        )}
      </CardFooter>
    </Card>
  )
}

function PlanInner() {
  const { sid } = useStudent()
  const params = useSearchParams()
  const router = useRouter()
  const tab = params.get("tab") ?? "path"
  useDockContext({ screen: "plan" })
  return (
    <div className="grid gap-6 lg:grid-cols-[minmax(0,1fr)_340px]">
      <section className="flex flex-col gap-4" aria-labelledby="plan-h">
        <h1 id="plan-h" className="text-3xl font-semibold">
          Your plan
        </h1>
        <Tabs value={tab} onValueChange={(v) => router.replace(`/s/${sid}/plan?tab=${v}`, { scroll: false })}>
          <TabsList>
            <TabsTrigger value="path">Path</TabsTrigger>
            <TabsTrigger value="semester">Semesters</TabsTrigger>
            <TabsTrigger value="week">This week</TabsTrigger>
            <TabsTrigger value="history">Changes</TabsTrigger>
          </TabsList>
          <TabsContent value="path" className="pt-4">
            <PathView sid={sid} />
          </TabsContent>
          <TabsContent value="semester" className="pt-4">
            <SemesterTab sid={sid} />
          </TabsContent>
          <TabsContent value="week" className="pt-4">
            <WeekTab sid={sid} />
          </TabsContent>
          <TabsContent value="history" className="pt-4">
            <HistoryTab sid={sid} />
          </TabsContent>
        </Tabs>
      </section>
      <aside className="flex flex-col gap-6" aria-label="Goal and choices">
        <StageBCard />
        <GoalCard />
        <OptionsCard sid={sid} />
      </aside>
    </div>
  )
}

export default function PlanPage() {
  return (
    <React.Suspense fallback={<Loading step="Opening your plan…" />}>
      <PlanInner />
    </React.Suspense>
  )
}
