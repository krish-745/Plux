"use client"

import * as React from "react"
import { GraduationCapIcon } from "lucide-react"

import { Button } from "@/components/ui/button"
import { Card, CardContent, CardDescription, CardFooter, CardHeader, CardTitle } from "@/components/ui/card"
import { Field, FieldDescription, FieldGroup, FieldLabel } from "@/components/ui/field"
import { Input } from "@/components/ui/input"
import { Spinner } from "@/components/ui/spinner"
import { ChangeCard } from "@/components/funda/change-card"
import { ErrorState } from "@/components/funda/states"
import { useStudent } from "@/components/funda/student-context"
import { post, type Change, type SemesterPlan } from "@/lib/api"
import { refreshAll, useApi } from "@/lib/use-api"

// Onboarding, Stage B (docs/product/systems.md 8.6): asked later, once, on the Plan tab, for students who joined
// through /start. Grades turn "assumed passed" into evidence; an F takes the course back into the plan. The server
// validates and re-plans; this only collects. It hides once a CGPA is saved.

const GRADES: [string, number][] = [
  ["Not sure", -1],
  ["10 (O / A+)", 10],
  ["9 (A)", 9],
  ["8 (B+)", 8],
  ["7 (B)", 7],
  ["6 (C+)", 6],
  ["5 (C)", 5],
  ["4 (D, a pass)", 4],
  ["Failed", 0],
]

const SELECT =
  "h-8 w-full min-w-0 rounded-lg border border-input bg-transparent px-2 text-sm outline-none focus-visible:border-ring focus-visible:ring-3 focus-visible:ring-ring/50 dark:bg-input/30"

type Out = { changed: boolean; version: number; change: Change | null }

export function StageBCard() {
  const { sid, student } = useStudent()
  const plan = useApi<SemesterPlan>(student?.joined && student.cgpa === null ? `students/${sid}/plan/semester` : null)
  const [open, setOpen] = React.useState(false)
  const [grades, setGrades] = React.useState<Record<string, number>>({})
  const [cgpa, setCgpa] = React.useState("")
  const [cap, setCap] = React.useState("")
  const [busy, setBusy] = React.useState(false)
  const [error, setError] = React.useState<Error | null>(null)
  const [done, setDone] = React.useState<Out | null>(null)

  if (!student?.joined) return null
  if (done) {
    return done.change ? (
      <ChangeCard change={done.change} compact />
    ) : (
      <Card>
        <CardHeader>
          <CardTitle className="text-base">Saved</CardTitle>
          <CardDescription>Your grades and limits are in. The plan didn&apos;t need to change.</CardDescription>
        </CardHeader>
      </Card>
    )
  }
  if (student.cgpa !== null) return null

  const courses = plan.data?.completed_named ?? []
  const cgpaN = cgpa.trim() === "" ? null : Number(cgpa)
  const capN = cap.trim() === "" ? null : Number(cap)
  const cgpaBad = cgpaN !== null && !(cgpaN >= 0 && cgpaN <= 10)
  const capBad = capN !== null && !(Number.isInteger(capN) && capN >= 0 && capN <= 40)
  const any = Object.keys(grades).length > 0 || cgpaN !== null || capN !== null

  async function save() {
    setBusy(true)
    setError(null)
    try {
      const out = await post<Out>(`students/${sid}/profile`, {
        grades,
        ...(cgpaN !== null ? { cgpa: cgpaN } : {}),
        ...(capN !== null ? { credit_headroom: capN } : {}),
      })
      setDone(out)
      refreshAll()
    } catch (e) {
      setError(e as Error)
    } finally {
      setBusy(false)
    }
  }

  return (
    <Card className="ring-2 ring-primary/20">
      <CardHeader>
        <CardDescription className="flex items-center gap-1.5">
          <GraduationCapIcon className="size-4" aria-hidden />
          When you have two minutes
        </CardDescription>
        <CardTitle className="text-base">Add your grades and limits</CardTitle>
      </CardHeader>
      {!open ? (
        <>
          <CardContent className="text-sm text-muted-foreground">
            We assumed you passed {courses.length ? <span className="num">{courses.length}</span> : "your"} earlier
            courses. Grades tell your plan how well, and a credit cap keeps each semester realistic.
          </CardContent>
          <CardFooter>
            <Button size="sm" variant="outline" onClick={() => setOpen(true)}>
              Add them
            </Button>
          </CardFooter>
        </>
      ) : (
        <>
          <CardContent className="flex flex-col gap-5">
            {plan.error && <ErrorState error={plan.error} onRetry={plan.reload} />}
            {courses.length > 0 && (
              <FieldGroup className="gap-3">
                {courses.map((c) => (
                  <Field key={c.code}>
                    <FieldLabel htmlFor={`g-${c.code}`} className="font-normal">
                      {c.name} <span className="num text-xs text-muted-foreground">{c.code}</span>
                    </FieldLabel>
                    <select
                      id={`g-${c.code}`}
                      className={SELECT}
                      value={grades[c.code] ?? -1}
                      onChange={(e) => {
                        const v = Number(e.target.value)
                        setGrades((g) => {
                          const n = { ...g }
                          if (v < 0) delete n[c.code]
                          else n[c.code] = v
                          return n
                        })
                      }}
                    >
                      {GRADES.map(([label, v]) => (
                        <option key={v} value={v}>
                          {label}
                        </option>
                      ))}
                    </select>
                  </Field>
                ))}
                <FieldDescription>Failed means the course comes back into your plan.</FieldDescription>
              </FieldGroup>
            )}
            <div className="grid grid-cols-2 gap-3">
              <Field data-invalid={cgpaBad || undefined}>
                <FieldLabel htmlFor="cgpa">CGPA</FieldLabel>
                <Input id="cgpa" inputMode="decimal" className="num" value={cgpa} onChange={(e) => setCgpa(e.target.value)} aria-invalid={cgpaBad || undefined} />
                {cgpaBad && <FieldDescription>0 to 10.</FieldDescription>}
              </Field>
              <Field data-invalid={capBad || undefined}>
                <FieldLabel htmlFor="cap">Credits next semester, at most</FieldLabel>
                <Input id="cap" inputMode="numeric" className="num" value={cap} onChange={(e) => setCap(e.target.value)} aria-invalid={capBad || undefined} />
                {capBad && <FieldDescription>A whole number, 0 to 40.</FieldDescription>}
              </Field>
            </div>
            {error && <ErrorState error={error} />}
          </CardContent>
          <CardFooter className="flex justify-between gap-2">
            <Button size="sm" variant="ghost" onClick={() => setOpen(false)} disabled={busy}>
              Later
            </Button>
            <Button size="sm" onClick={save} disabled={busy || !any || cgpaBad || capBad}>
              {busy && <Spinner data-icon="inline-start" />}
              Save and re-plan
            </Button>
          </CardFooter>
        </>
      )}
    </Card>
  )
}
