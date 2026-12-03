"use client"

import Link from "next/link"
import { ArrowRightIcon, FlaskConicalIcon, SettingsIcon } from "lucide-react"

import { Badge } from "@/components/ui/badge"
import { Button } from "@/components/ui/button"
import { Card, CardContent, CardDescription, CardFooter, CardHeader, CardTitle } from "@/components/ui/card"
import { ErrorState, Loading } from "@/components/funda/states"
import { type Student } from "@/lib/api"
import { useApi } from "@/lib/use-api"

const WHY: Record<string, string> = {
  GOAL_SDE: "Wants a software engineering job. Watch the plan bend toward systems and algorithms.",
  GOAL_AI: "Wants to build with AI. A different goal, so a different path through the same courses.",
}

export default function Pick() {
  const { data, error, loading, reload } = useApi<Student[]>("students")
  return (
    <main className="mx-auto flex min-h-svh w-full max-w-5xl flex-col gap-10 px-4 py-12 sm:py-16">
      <header className="flex flex-col gap-3">
        <p className="text-sm font-medium tracking-wide text-muted-foreground uppercase">Funda, prototype 1</p>
        <h1 className="max-w-2xl text-4xl font-semibold sm:text-5xl">
          A study plan that changes when your answers do, and tells you why.
        </h1>
        <p className="max-w-2xl text-muted-foreground">
          Pick a student to see their week. Answer a few questions and the plan re-plans on what you&apos;ve shown,
          not what you claimed.
        </p>
      </header>

      {loading && !data && <Loading step="Loading the students and their first plans…" />}
      {error && <ErrorState error={error} onRetry={reload} />}

      {data && (
        <ul className="grid gap-4 md:grid-cols-3">
          {data.map((s) => (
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
                    Year {s.year}, semester {s.semester} · CGPA <span className="num">{s.cgpa.toFixed(2)}</span>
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
                  <Button className="w-full" render={<Link href={`/s/${s.id}`} />}>
                    Open {s.id}&apos;s week
                    <ArrowRightIcon data-icon="inline-end" />
                  </Button>
                </CardFooter>
              </Card>
            </li>
          ))}
        </ul>
      )}

      <footer className="flex flex-wrap items-center justify-between gap-3 border-t pt-6 text-sm text-muted-foreground">
        <p>All three students are made up. No real student data is in this build.</p>
        <Button variant="outline" size="sm" render={<Link href="/admin" />}>
          <SettingsIcon data-icon="inline-start" />
          Admin and time machine
        </Button>
      </footer>
    </main>
  )
}
