"use client"

import * as React from "react"
import Link from "next/link"
import { ArrowRightIcon, FlaskConicalIcon, SearchIcon, SettingsIcon, SparklesIcon, UserRoundIcon } from "lucide-react"

import { Badge } from "@/components/ui/badge"
import { Button } from "@/components/ui/button"
import { Card, CardContent, CardDescription, CardFooter, CardHeader, CardTitle } from "@/components/ui/card"
import { Input } from "@/components/ui/input"
import { ErrorState, Loading } from "@/components/funda/states"
import { type Student } from "@/lib/api"
import { useApi } from "@/lib/use-api"

const WHY: Record<string, string> = {
  GOAL_SDE: "Wants a software engineering job. Watch the plan bend toward systems and algorithms.",
  GOAL_AI: "Wants to build with AI. A different goal, so a different path through the same courses.",
}
const WALKTHROUGH = 3 // the API lists the three walkthrough students first

export default function Home() {
  const { data, error, loading, reload } = useApi<Student[]>("students")
  const [q, setQ] = React.useState("")
  const joined = (data ?? []).filter((s) => s.joined)
  const seed = (data ?? []).filter((s) => !s.joined)
  const walk = seed.slice(0, WALKTHROUGH)
  const rest = seed.slice(WALKTHROUGH)
  const needle = q.trim().toLowerCase()
  const shown = needle
    ? rest.filter((s) => `${s.id} ${s.goal} semester ${s.semester}`.toLowerCase().includes(needle))
    : rest

  return (
    <main className="mx-auto flex min-h-svh w-full max-w-5xl flex-col gap-12 px-4 py-12 sm:py-16">
      <header className="flex flex-col gap-4">
        <p className="text-sm font-medium tracking-wide text-muted-foreground uppercase">Funda, prototype 1.1</p>
        <h1 className="max-w-2xl font-heading text-4xl font-semibold text-balance sm:text-5xl">
          A study plan that changes when your answers do, and tells you why.
        </h1>
        <p className="max-w-2xl text-muted-foreground text-pretty">
          Tell Funda your degree and your goal, answer a short check, and get a plan built from your answers.
        </p>
        <div className="flex flex-wrap items-center gap-3">
          <Button size="lg" render={<Link href="/start" />}>
            <SparklesIcon data-icon="inline-start" />
            I&apos;m new: build my plan
          </Button>
          <span className="text-sm text-muted-foreground">About 3 minutes. We only ask for a first name.</span>
        </div>
      </header>

      {loading && !data && <Loading step="Loading the students and their first plans…" />}
      {error && <ErrorState error={error} onRetry={reload} />}

      {joined.length > 0 && (
        <section className="flex flex-col gap-4" aria-labelledby="joined-h">
          <h2 id="joined-h" className="text-lg font-semibold">
            Students who joined here
          </h2>
          <ul className="grid gap-3 sm:grid-cols-2 md:grid-cols-3">
            {joined.map((s) => (
              <li key={s.id}>
                <Link
                  href={`/s/${s.id}`}
                  className="flex items-center gap-3 rounded-xl border p-4 transition-colors duration-150 hover:bg-muted focus-visible:ring-3 focus-visible:ring-ring/50 focus-visible:outline-none"
                >
                  <UserRoundIcon className="size-5 shrink-0 text-muted-foreground" aria-hidden />
                  <span className="min-w-0 flex-1">
                    <span className="block truncate font-medium">{s.name ?? s.id}</span>
                    <span className="block truncate text-sm text-muted-foreground">
                      {s.goal} · semester <span className="num">{s.semester}</span>
                    </span>
                  </span>
                  <ArrowRightIcon className="size-4 text-muted-foreground" aria-hidden />
                </Link>
              </li>
            ))}
          </ul>
        </section>
      )}

      {data && walk.length > 0 && (
        <section className="flex flex-col gap-4" aria-labelledby="walk-h">
          <div className="flex flex-col gap-1">
            <h2 id="walk-h" className="text-lg font-semibold">
              Or watch three students
            </h2>
            <p className="text-sm text-muted-foreground">
              Each has a different goal, so each takes a different path through the same courses. Answer their questions and watch the plan change.
            </p>
          </div>
          <ul className="grid gap-4 md:grid-cols-3">
            {walk.map((s) => (
              <li key={s.id}>
                <Card className="h-full transition-shadow duration-150 hover:shadow-md">
                  <CardHeader>
                    <CardTitle className="flex items-center gap-2 font-heading text-xl">
                      {s.id}
                      {s.synthetic && (
                        <Badge variant="outline">
                          <FlaskConicalIcon data-icon="inline-start" />
                          Synthetic
                        </Badge>
                      )}
                    </CardTitle>
                    <CardDescription>
                      Year {s.year}, semester {s.semester}
                      {s.cgpa !== null && (
                        <>
                          {" "}
                          · CGPA <span className="num">{s.cgpa.toFixed(2)}</span>
                        </>
                      )}
                    </CardDescription>
                  </CardHeader>
                  <CardContent className="flex flex-1 flex-col gap-3">
                    <div className="flex flex-wrap items-center gap-2">
                      <Badge>{s.goal}</Badge>
                      {s.readiness && !s.readiness.has_topic_map && (
                        <Badge variant="outline">No topic map for this goal yet</Badge>
                      )}
                    </div>
                    <p className="text-sm text-muted-foreground">
                      {WHY[s.goal_id] ??
                        "Wants to be a designer. That goal has no topic map yet, so the plan sticks to compulsory courses and says so."}
                    </p>
                    <dl className="grid grid-cols-2 gap-2 text-sm">
                      <div>
                        <dt className="text-xs text-muted-foreground">Study time</dt>
                        <dd className="num">{s.weekly_hours} h a week</dd>
                      </div>
                      <div>
                        <dt className="text-xs text-muted-foreground">Says they know</dt>
                        <dd className="num">{s.claims} topics</dd>
                      </div>
                    </dl>
                  </CardContent>
                  <CardFooter>
                    <Button className="w-full" variant="outline" render={<Link href={`/s/${s.id}`} />}>
                      Open {s.id}&apos;s week
                      <ArrowRightIcon data-icon="inline-end" />
                    </Button>
                  </CardFooter>
                </Card>
              </li>
            ))}
          </ul>
        </section>
      )}

      {data && rest.length > 0 && (
        <section className="flex flex-col gap-4" aria-labelledby="all-h">
          <div className="flex flex-wrap items-end justify-between gap-3">
            <div className="flex flex-col gap-1">
              <h2 id="all-h" className="text-lg font-semibold">
                All demo students
              </h2>
              <p className="num text-sm text-muted-foreground">{rest.length} more synthetic students, each with a plan.</p>
            </div>
            <div className="relative w-full sm:w-64">
              <SearchIcon className="pointer-events-none absolute top-1/2 left-2.5 size-4 -translate-y-1/2 text-muted-foreground" aria-hidden />
              <Input
                aria-label="Filter demo students"
                placeholder="Goal, semester or id"
                className="pl-8"
                value={q}
                onChange={(e) => setQ(e.target.value)}
              />
            </div>
          </div>
          {shown.length ? (
            <ul className="grid gap-2 sm:grid-cols-2 lg:grid-cols-3">
              {shown.map((s) => (
                <li key={s.id}>
                  <Link
                    href={`/s/${s.id}`}
                    className="flex items-center justify-between gap-2 rounded-lg border px-3 py-2.5 text-sm transition-colors duration-150 hover:bg-muted focus-visible:ring-3 focus-visible:ring-ring/50 focus-visible:outline-none"
                  >
                    <span className="num font-medium">{s.id}</span>
                    <span className="min-w-0 flex-1 truncate text-muted-foreground">
                      {s.goal} · sem <span className="num">{s.semester}</span>
                    </span>
                    <ArrowRightIcon className="size-4 shrink-0 text-muted-foreground" aria-hidden />
                  </Link>
                </li>
              ))}
            </ul>
          ) : (
            <p className="rounded-lg border border-dashed p-4 text-sm text-muted-foreground">
              No demo student matches &ldquo;{q}&rdquo;.{" "}
              <button type="button" className="underline underline-offset-4" onClick={() => setQ("")}>
                Clear the filter
              </button>
            </p>
          )}
        </section>
      )}

      <footer className="flex flex-wrap items-center justify-between gap-3 border-t pt-6 text-sm text-muted-foreground">
        <p>Every demo student is made up. No real student data is in this build.</p>
        <Button variant="outline" size="sm" render={<Link href="/admin" />}>
          <SettingsIcon data-icon="inline-start" />
          Admin and time machine
        </Button>
      </footer>
    </main>
  )
}
