"use client"

import * as React from "react"
import Link from "next/link"
import { usePathname } from "next/navigation"
import { ArrowLeftIcon, MenuIcon, MoonIcon, SunIcon } from "lucide-react"
import { useTheme } from "next-themes"

import { Button } from "@/components/ui/button"
import { Sheet, SheetContent, SheetDescription, SheetTitle, SheetTrigger } from "@/components/ui/sheet"
import { TooltipProvider } from "@/components/ui/tooltip"
import { ADMIN_ROUTES } from "@/components/admin/nav"
import type { FullStatus } from "@/lib/admin-a"
import { useApi } from "@/lib/use-api"
import { cn } from "@/lib/utils"

const GROUPS = ["Look", "Try", "Measure", "Change"] as const

function useActive() {
  const path = usePathname()
  return (href: string) => (href === "/admin" ? path === "/admin" : path === href || path.startsWith(href + "/"))
}

function NavList({ onPick }: { onPick?: () => void }) {
  const active = useActive()
  return (
    <nav aria-label="Console" className="flex flex-col gap-4">
      {GROUPS.map((g) => (
        <div key={g} className="flex flex-col gap-0.5">
          <p className="px-2.5 pb-1 text-[11px] font-medium tracking-wide text-muted-foreground uppercase">{g}</p>
          {ADMIN_ROUTES.filter((r) => r.group === g).map((r) => (
            <Link
              key={r.href}
              href={r.href}
              title={r.question}
              onClick={onPick}
              aria-current={active(r.href) ? "page" : undefined}
              className={cn(
                "rounded-md px-2.5 py-1.5 text-sm text-muted-foreground transition-colors duration-150 hover:bg-muted hover:text-foreground",
                active(r.href) && "bg-muted font-medium text-foreground"
              )}
            >
              {r.label}
            </Link>
          ))}
        </div>
      ))}
    </nav>
  )
}

function StatusChip() {
  const { data } = useApi<FullStatus>("admin/status")
  if (!data) return <span className="text-xs text-muted-foreground">Checking the model…</span>
  const fake = !!data.llm.door?.fake
  const on = !fake && !!data.llm.model && !!data.llm.preflight?.ok
  return (
    <span className="inline-flex items-center gap-1.5 rounded-full border px-2 py-0.5 text-xs whitespace-nowrap" title={data.llm.model ?? "No model set"}>
      <span aria-hidden className={cn("size-2 rounded-full", on ? "bg-[var(--viz-3)]" : "bg-[var(--viz-4)]")} />
      {fake ? "Offline stand-in" : on ? "Model on" : "Model off"}
    </span>
  )
}

function ThemeToggle() {
  const { resolvedTheme, setTheme } = useTheme()
  const mounted = React.useSyncExternalStore(
    () => () => {},
    () => true,
    () => false
  )
  return (
    <Button variant="ghost" size="icon" aria-label="Switch light or dark" onClick={() => setTheme(resolvedTheme === "dark" ? "light" : "dark")}>
      {mounted && resolvedTheme === "dark" ? <SunIcon /> : <MoonIcon />}
    </Button>
  )
}

export function AdminShell({ children }: { children: React.ReactNode }) {
  const [open, setOpen] = React.useState(false)
  const path = usePathname()
  const current = ADMIN_ROUTES.find((r) => (r.href === "/admin" ? path === "/admin" : path.startsWith(r.href)))
  return (
    <TooltipProvider>
      <div className="mx-auto flex min-h-svh w-full max-w-7xl">
        <aside className="sticky top-0 hidden h-svh w-52 shrink-0 flex-col gap-4 overflow-y-auto border-r px-3 py-4 lg:flex">
          <Link href="/admin" className="flex items-center gap-2 px-2.5 font-heading text-lg font-semibold">
            <span className="grid size-7 place-items-center rounded-md bg-primary text-primary-foreground" aria-hidden>
              p
            </span>
            Plux console
          </Link>
          <NavList />
          <div className="mt-auto flex flex-col gap-2">
            <StatusChip />
            <div className="flex items-center gap-1">
              <Button nativeButton={false} variant="ghost" size="sm" render={<Link href="/" />}>
                <ArrowLeftIcon data-icon="inline-start" />
                Student app
              </Button>
              <ThemeToggle />
            </div>
          </div>
        </aside>
        <div className="flex min-w-0 flex-1 flex-col">
          <header className="sticky top-0 z-30 flex h-14 items-center gap-2 border-b bg-background/90 px-4 backdrop-blur lg:hidden">
            <Sheet open={open} onOpenChange={setOpen}>
              <SheetTrigger render={<Button variant="ghost" size="icon" aria-label="Open the console menu" />}>
                <MenuIcon />
              </SheetTrigger>
              <SheetContent side="left" className="overflow-y-auto p-4">
                <SheetTitle>Console</SheetTitle>
                <SheetDescription className="sr-only">Pick a view</SheetDescription>
                <NavList onPick={() => setOpen(false)} />
                <div className="mt-2 flex flex-col gap-2">
                  <StatusChip />
                  <Button nativeButton={false} variant="outline" size="sm" render={<Link href="/" />}>
                    <ArrowLeftIcon data-icon="inline-start" />
                    Back to the student app
                  </Button>
                </div>
              </SheetContent>
            </Sheet>
            <span className="min-w-0 flex-1 truncate font-medium">{current?.label ?? "Console"}</span>
            <StatusChip />
            <ThemeToggle />
          </header>
          <main className="flex w-full min-w-0 flex-col gap-6 px-4 py-6 sm:py-8 lg:px-8">{children}</main>
        </div>
      </div>
    </TooltipProvider>
  )
}
