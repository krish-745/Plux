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

/** A text tab with an underline when active (Linear/GitHub style). */
function NavTab({ href, active, label }: { href: string; active: boolean; label: string }) {
  return (
    <Link
      href={href}
      aria-current={active ? "page" : undefined}
      className={cn(
        "relative flex items-center text-sm whitespace-nowrap text-muted-foreground transition-colors duration-150 hover:text-foreground focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-ring",
        active &&
          "font-medium text-foreground after:absolute after:inset-x-0 after:-bottom-px after:h-0.5 after:bg-primary"
      )}
    >
      {label}
    </Link>
  )
}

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
  const isActive = (href: string) => (href === "" ? path === base : path.startsWith(base + href))
  return (
    <header className="sticky top-0 z-30 border-b bg-background/95 backdrop-blur supports-backdrop-filter:bg-background/80">
      <div className="mx-auto flex h-12 max-w-6xl items-center gap-4 px-4">
        <Link href="/" className="flex items-center gap-1.5 rounded-sm text-sm font-semibold tracking-tight">
          <span
            className="grid size-5 place-items-center rounded-[4px] bg-primary text-[11px] font-semibold text-primary-foreground"
            aria-hidden
          >
            f
          </span>
          Funda
        </Link>
        <nav aria-label="Main" className="hidden h-full items-stretch gap-4 sm:flex">
          {NAV.map((n) => (
            <NavTab key={n.href} href={base + n.href} active={isActive(n.href)} label={n.label} />
          ))}
        </nav>
        <div className="ml-auto flex items-center gap-1">
          {student && (
            <span className="mr-2 hidden items-center gap-2 text-xs text-muted-foreground md:flex">
              <span className="font-mono text-foreground">{student.id}</span>
              <Badge variant="outline" className="rounded-[4px] font-normal">
                {student.goal}
              </Badge>
              {day !== undefined && <span className="num font-mono">{dayLabel(day)}</span>}
            </span>
          )}
          <Button
            variant="ghost"
            size="icon-sm"
            aria-label="Switch light or dark"
            onClick={() => setTheme(resolvedTheme === "dark" ? "light" : "dark")}
          >
            {mounted && resolvedTheme === "dark" ? <SunIcon strokeWidth={1.5} /> : <MoonIcon strokeWidth={1.5} />}
          </Button>
          <Button variant="ghost" size="icon-sm" aria-label="Pick another student" render={<Link href="/" />}>
            <UsersIcon strokeWidth={1.5} />
          </Button>
          <Button variant="ghost" size="icon-sm" aria-label="Admin" render={<Link href={`/admin?from=${sid}`} />}>
            <SettingsIcon strokeWidth={1.5} />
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
      <nav aria-label="Main" className="flex h-9 items-stretch gap-4 overflow-x-auto px-4 sm:hidden">
        {NAV.map((n) => (
          <NavTab key={n.href} href={base + n.href} active={isActive(n.href)} label={n.label} />
        ))}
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
