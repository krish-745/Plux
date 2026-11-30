"use client"

import * as React from "react"
import Link from "next/link"
import { usePathname } from "next/navigation"
import { GraduationCapIcon, MoonIcon, SettingsIcon, SunIcon, UsersIcon } from "lucide-react"
import { useTheme } from "next-themes"

import { Badge } from "@/components/ui/badge"
import { Button } from "@/components/ui/button"
import { cn } from "@/lib/utils"
import { dayLabel, type Nudge, type Student } from "@/lib/api"
import { useApi } from "@/lib/use-api"
import { ProfessorDock } from "@/components/funda/professor-dock"
import { MovePill } from "@/components/funda/move-pill"
import { StudentProvider, useStudent } from "@/components/funda/student-context"
import { useWide } from "@/lib/use-wide"

const NAV = [
  { href: "", label: "Today" },
  { href: "/plan", label: "Plan" },
  { href: "/you", label: "What you know" },
]

function Header({ day }: { day?: number }) {
  const { sid, student, setDockOpen } = useStudent()
  const nudges = useApi<Nudge[]>(`students/${sid}/nudges`) // Part 4 §4.5: a chip, never an interruption
  const path = usePathname()
  const { resolvedTheme, setTheme } = useTheme()
  // The theme is only known in the browser; render a neutral icon until then (no hydration mismatch).
  const mounted = React.useSyncExternalStore(
    () => () => {},
    () => true,
    () => false
  )
  const base = `/s/${sid}`
  return (
    <header className="sticky top-0 z-30 border-b bg-background/90 backdrop-blur supports-backdrop-filter:bg-background/75">
      <div className="mx-auto flex h-14 max-w-6xl items-center gap-3 px-4">
        <Link href="/" className="flex items-center gap-2 rounded-md font-heading text-lg font-semibold">
          <span className="grid size-7 place-items-center rounded-md bg-primary text-primary-foreground" aria-hidden>
            f
          </span>
          Funda
        </Link>
        <nav aria-label="Main" className="ml-2 hidden items-center gap-1 sm:flex">
          {NAV.map((n) => {
            const href = base + n.href
            const active = n.href === "" ? path === base : path.startsWith(href)
            return (
              <Link
                key={n.href}
                href={href}
                aria-current={active ? "page" : undefined}
                className={cn(
                  "rounded-md px-2.5 py-1.5 text-sm text-muted-foreground transition-colors duration-150 hover:bg-muted hover:text-foreground",
                  active && "bg-muted font-medium text-foreground"
                )}
              >
                {n.label}
              </Link>
            )
          })}
        </nav>
        <div className="ml-auto flex items-center gap-2">
          {student && (
            <span className="hidden items-center gap-2 text-sm md:flex">
              <span className="font-medium">{student.id}</span>
              <Badge variant="secondary">{student.goal}</Badge>
              {day !== undefined && <span className="num text-xs text-muted-foreground">{dayLabel(day)}</span>}
            </span>
          )}
          <Button
            variant="ghost"
            size="icon"
            aria-label="Switch light or dark"
            onClick={() => setTheme(resolvedTheme === "dark" ? "light" : "dark")}
          >
            {mounted && resolvedTheme === "dark" ? <SunIcon /> : <MoonIcon />}
          </Button>
          <Button variant="ghost" size="icon" aria-label="Pick another student" render={<Link href="/" />}>
            <UsersIcon />
          </Button>
          <Button variant="ghost" size="icon" aria-label="Admin" render={<Link href={`/admin?from=${sid}`} />}>
            <SettingsIcon />
          </Button>
          <Button
            onClick={() => setDockOpen(true)}
            aria-label={nudges.data?.length ? `Ask the Professor: ${nudges.data.length} new` : "Ask the Professor"}
            className="relative"
          >
            <GraduationCapIcon data-icon="inline-start" />
            <span className="hidden sm:inline">Ask the Professor</span>
            <span className="sm:hidden">Ask</span>
            {!!nudges.data?.length && (
              <Badge variant="secondary" className="ml-1 h-5 min-w-5 px-1 text-xs" aria-hidden>
                {nudges.data.length}
              </Badge>
            )}
          </Button>
        </div>
      </div>
      <nav aria-label="Main" className="flex gap-1 overflow-x-auto px-4 pb-2 sm:hidden">
        {NAV.map((n) => {
          const href = base + n.href
          const active = n.href === "" ? path === base : path.startsWith(href)
          return (
            <Link
              key={n.href}
              href={href}
              aria-current={active ? "page" : undefined}
              className={cn(
                "rounded-md px-2.5 py-1.5 text-sm whitespace-nowrap text-muted-foreground",
                active && "bg-muted font-medium text-foreground"
              )}
            >
              {n.label}
            </Link>
          )
        })}
      </nav>
    </header>
  )
}

export function Shell({ sid, children }: { sid: string; children: React.ReactNode }) {
  const students = useApi<Student[]>("students")
  const status = useApi<{ students: { id: string; day: number }[] }>("admin/status")
  const student = students.data?.find((s) => s.id === sid)
  const day = status.data?.students.find((s) => s.id === sid)?.day
  return (
    <StudentProvider sid={sid} student={student}>
      <Page day={day}>{children}</Page>
      <ProfessorDock />
      <MovePill />
    </StudentProvider>
  )
}

/** On a wide screen the open dock is a side panel: the page makes room for it instead of sitting under a backdrop. */
function Page({ day, children }: { day?: number; children: React.ReactNode }) {
  const { dockOpen } = useStudent()
  const wide = useWide()
  return (
    <div className={cn("transition-[padding] duration-200 ease-out", wide && dockOpen && "pr-[28rem]")}>
      <Header day={day} />
      <main className="mx-auto w-full max-w-6xl px-4 py-6 sm:py-8">{children}</main>
    </div>
  )
}
