"use client"

import * as React from "react"
import Link from "next/link"
import { useSearchParams } from "next/navigation"
import { PauseIcon, PlayIcon } from "lucide-react"

import { Badge } from "@/components/ui/badge"
import { Button } from "@/components/ui/button"
import { Tooltip, TooltipContent, TooltipTrigger } from "@/components/ui/tooltip"
import { ErrorState, Loading } from "@/components/funda/states"
import { Sparkline } from "@/components/admin/charts"
import { DigestCard, Empty, PageHead, Section } from "@/components/admin/a-shared"
import type { Attention, Digest, Feed, FeedItem, Kpi, Overview } from "@/lib/admin-a"
import { api } from "@/lib/api"
import { useApi } from "@/lib/use-api"

function KpiTile({ k }: { k: Kpi }) {
  return (
    <div className="flex min-w-0 flex-col gap-1 rounded-lg border bg-card p-3">
      <div className="flex items-center justify-between gap-2">
        <span className="flex min-w-0 items-center gap-1 text-xs text-muted-foreground">
          <span className="truncate">{k.label}</span>
          <Tooltip>
            <TooltipTrigger render={<button type="button" aria-label={`About ${k.label}`} className="shrink-0 rounded text-[10px] underline decoration-dotted" />}>
              ?
            </TooltipTrigger>
            <TooltipContent className="max-w-64">{k.tip}</TooltipContent>
          </Tooltip>
        </span>
        <span className="shrink-0 rounded-full bg-muted px-1.5 py-0.5 text-[10px] text-muted-foreground">{k.tag}</span>
      </div>
      <div className="flex items-end justify-between gap-2">
        <span className="font-heading text-2xl leading-none tabular-nums">{k.value.toLocaleString()}</span>
        <Sparkline points={k.series} />
      </div>
      <span className="text-xs text-muted-foreground tabular-nums">
        {k.recent.toLocaleString()} in the last week · {k.students} students
      </span>
    </div>
  )
}

function AttentionList() {
  const params = useSearchParams()
  const { data, error, reload } = useApi<Attention>("admin/attention")
  const [group, setGroup] = React.useState<string>(params.get("group") ?? "all")
  if (error) return <ErrorState error={error} onRetry={reload} />
  if (!data) return <Loading step="Finding who needs a look…" rows={2} />
  const rows = data.rows.filter((r) => group === "all" || r.kind === group)
  const cur = data.groups.find((g) => g.kind === group)
  return (
    <Section title="Who needs attention" hint={`${data.line} Worst first.`}>
      <div className="flex flex-wrap gap-1.5" role="group" aria-label="Filter by reason">
        <Button size="sm" variant={group === "all" ? "default" : "outline"} onClick={() => setGroup("all")}>
          All
        </Button>
        {data.groups.map((g) => (
          <Tooltip key={g.kind}>
            <TooltipTrigger
              render={
                <Button
                  size="sm"
                  variant={group === g.kind ? "default" : "outline"}
                  aria-pressed={group === g.kind}
                  onClick={() => setGroup(g.kind)}
                  className={g.available ? "" : "opacity-60"}
                />
              }
            >
              {g.label}
              <span className="tabular-nums">{g.available ? g.count : "n/a"}</span>
            </TooltipTrigger>
            <TooltipContent className="max-w-64">{g.tip}</TooltipContent>
          </Tooltip>
        ))}
      </div>
      {cur && !cur.available && <Empty>This one needs hidden truth (dev only), so it can&apos;t be shown here. {cur.note}</Empty>}
      {cur?.available && rows.length === 0 && <Empty>Nobody in this group.</Empty>}
      {!cur && rows.length === 0 && <Empty>Nobody needs attention.</Empty>}
      {rows.length > 0 && (
        <ul className="flex max-h-[28rem] flex-col divide-y overflow-y-auto rounded-lg border">
          {rows.slice(0, 100).map((r) => (
            <li key={r.student + r.kind} className="flex flex-wrap items-center gap-x-3 gap-y-1 px-3 py-2 text-sm">
              <span className="w-12 font-medium">{r.student}</span>
              <Badge variant="outline">{r.kind_label}</Badge>
              <span className="min-w-0 flex-1 basis-48 text-muted-foreground">
                {r.reason}
                {r.more > 0 && <span className="tabular-nums"> (+{r.more} more)</span>}
              </span>
              <span className="rounded-full bg-muted px-1.5 py-0.5 text-[10px] text-muted-foreground">{r.tag}</span>
              <Button nativeButton={false} size="sm" variant="ghost" render={<Link href={`/admin/students/${r.student}`} />}>
                Open journey
              </Button>
            </li>
          ))}
        </ul>
      )}
      {data.rows.length > 100 && group === "all" && <p className="text-xs text-muted-foreground">Showing 100 of {data.rows.length}.</p>}
    </Section>
  )
}

function useFeed() {
  const [items, setItems] = React.useState<FeedItem[]>([])
  const [fresh, setFresh] = React.useState<Set<number>>(new Set())
  const [paused, setPaused] = React.useState(false)
  const [error, setError] = React.useState<string | null>(null)
  const [loaded, setLoaded] = React.useState(false)
  const cursor = React.useRef(0)
  const first = React.useRef(true)

  React.useEffect(() => {
    if (paused) return
    let live = true
    async function pull() {
      if (document.hidden) return
      try {
        const f = await api<Feed>(`admin/feed?after=${cursor.current}&limit=50`)
        if (!live) return
        setError(null)
        setLoaded(true)
        if (f.items.length) {
          cursor.current = Math.max(cursor.current, f.cursor)
          const isFirst = first.current
          first.current = false
          if (!isFirst) setFresh(new Set(f.items.map((i) => i.seq)))
          setItems((old) => [...f.items, ...old].slice(0, 50))
        } else if (f.cursor) cursor.current = f.cursor
      } catch (e) {
        if (live) setError((e as Error).message)
      }
    }
    void pull()
    const t = setInterval(pull, 5000)
    const vis = () => !document.hidden && void pull()
    document.addEventListener("visibilitychange", vis)
    return () => {
      live = false
      clearInterval(t)
      document.removeEventListener("visibilitychange", vis)
    }
  }, [paused])
  return { items, fresh, paused, setPaused, error, loaded }
}

function Live() {
  const { items, fresh, paused, setPaused, error, loaded } = useFeed()
  return (
    <Section title="What is happening now" hint="Newest first. Checks every 5 seconds while this tab is open.">
      <div className="flex items-center gap-2">
        <Button size="sm" variant="outline" onClick={() => setPaused(!paused)}>
          {paused ? <PlayIcon data-icon="inline-start" /> : <PauseIcon data-icon="inline-start" />}
          {paused ? "Resume" : "Pause"}
        </Button>
        <span className="text-xs text-muted-foreground" role="status">
          {paused ? "Paused." : error ? `Can't reach the feed: ${error}` : loaded ? "Live." : "Loading…"}
        </span>
      </div>
      {loaded && items.length === 0 && <Empty>Nothing has happened yet. Answers, plan changes and edits appear here.</Empty>}
      {items.length > 0 && (
        <ul className="flex max-h-96 flex-col divide-y overflow-y-auto rounded-lg border text-sm">
          {items.map((i) => (
            <li key={i.seq} className={"flex flex-wrap items-baseline gap-x-2 px-3 py-1.5 " + (fresh.has(i.seq) ? "animate-in fade-in duration-500" : "")}>
              <Link href={`/admin/students/${i.student}`} className="w-12 font-medium underline-offset-2 hover:underline">
                {i.student}
              </Link>
              <Badge variant="outline">{i.kind}</Badge>
              <span className="min-w-0 flex-1 basis-48">{i.text}</span>
              <span className="text-xs text-muted-foreground tabular-nums">day {Math.round(i.day * 10) / 10}</span>
            </li>
          ))}
        </ul>
      )}
    </Section>
  )
}

export function OverviewView() {
  const params = useSearchParams()
  const from = params.get("from")
  const ov = useApi<Overview>("admin/overview")
  const dg = useApi<Digest>("admin/digest/cohort")
  return (
    <>
      <PageHead title="Overview" line={ov.data?.line ?? "Who needs attention, and what's happening now?"} tag={ov.data?.tag} />
      {from && (
        <p className="text-sm">
          You came from {from}.{" "}
          <Link className="underline underline-offset-2" href={`/admin/students/${from}`}>
            Open their journey
          </Link>
        </p>
      )}
      <React.Suspense fallback={<Loading step="Opening the attention list…" rows={2} />}>
        <AttentionList />
      </React.Suspense>
      <Section title="The numbers" hint="Each tile says how many students it covers and what kind of data it is.">
        {ov.error ? (
          <ErrorState error={ov.error} onRetry={ov.reload} />
        ) : !ov.data ? (
          <Loading step="Counting…" rows={1} />
        ) : (
          <div className="grid grid-cols-1 gap-3 min-[480px]:grid-cols-2 xl:grid-cols-3">
            {ov.data.kpis.map((k) => (
              <KpiTile key={k.key} k={k} />
            ))}
          </div>
        )}
      </Section>
      {dg.error ? null : dg.data ? <DigestCard digest={dg.data} title="The cohort in a few lines" /> : <Loading step="Writing the cohort summary…" rows={1} />}
      <Live />
    </>
  )
}
