"use client"

import * as React from "react"
import { CheckIcon, DownloadIcon, Trash2Icon, XIcon } from "lucide-react"
import { toast } from "sonner"

import { Badge } from "@/components/ui/badge"
import { Button } from "@/components/ui/button"
import { Progress } from "@/components/ui/progress"
import { Empty, Section, msgOf } from "@/components/admin/a-shared"
import { api } from "@/lib/api"
import { resolveStt, type SpeechConfig } from "@/lib/speech/client"
import { cachedBytes, downloadModel, localModels, mb, removeModel, type LocalModel } from "@/lib/speech/models"

type Row = { model: LocalModel; have: number; state: "idle" | "downloading" | "error"; error?: string }

const ROLE = { in: "Speech to text", out: "The Professor's voice" } as const

async function check(): Promise<{ c: SpeechConfig; rows: Row[] }> {
  const c = await resolveStt(await api<SpeechConfig>("speech/config"))
  const ms = c.enabled && !c.fake ? await localModels(c) : []
  const rows = await Promise.all(ms.map(async (m) => ({ model: m, have: await cachedBytes(m), state: "idle" as const })))
  return { c, rows }
}

/** Admin > System: the speech models that run in this browser, how much of each is on this device, and a download
 *  with progress, so a demo's first question doesn't wait on 157 MB (Part 5 v4). */
export function SpeechModels() {
  const [cfg, setCfg] = React.useState<SpeechConfig | null>(null)
  const [rows, setRows] = React.useState<Row[] | null>(null)
  const [failed, setFailed] = React.useState<string | null>(null)
  const [usage, setUsage] = React.useState<number | null>(null)
  const aborts = React.useRef(new Map<string, AbortController>())

  const refreshUsage = React.useCallback(() => {
    void navigator.storage?.estimate?.().then((e) => setUsage(e.usage ?? null), () => setUsage(null))
  }, [])

  React.useEffect(() => {
    let live = true
    check()
      .then(({ c, rows }) => {
        if (!live) return
        setCfg(c)
        setRows(rows)
        refreshUsage()
      })
      .catch((e) => live && setFailed(msgOf(e)))
    const mine = aborts.current
    return () => {
      live = false
      mine.forEach((a) => a.abort())
    }
  }, [refreshUsage])

  const patch = (id: string, p: Partial<Row>) =>
    setRows((rs) => rs?.map((r) => (r.model.id === id ? { ...r, ...p } : r)) ?? rs)

  async function download(m: LocalModel) {
    const ac = new AbortController()
    aborts.current.set(m.id, ac)
    patch(m.id, { state: "downloading", error: undefined })
    try {
      await downloadModel(m, (have) => patch(m.id, { have }), ac.signal)
      patch(m.id, { state: "idle", have: m.bytes })
      toast.success(`${m.name} is on this device.`)
    } catch (e) {
      if (ac.signal.aborted) patch(m.id, { state: "idle", have: await cachedBytes(m) })
      else patch(m.id, { state: "error", error: msgOf(e), have: await cachedBytes(m) })
    } finally {
      aborts.current.delete(m.id)
      refreshUsage()
    }
  }

  async function remove(m: LocalModel) {
    await removeModel(m)
    patch(m.id, { have: await cachedBytes(m), state: "idle", error: undefined })
    toast.success(`${m.name} removed from this device.`)
    refreshUsage()
  }

  const hint = "Speech runs in this browser, so each device downloads its own copy once, from this app only."
  if (failed) return <Section title="Speech models on this device" hint={hint}><Empty>Couldn&apos;t check: {failed}</Empty></Section>
  if (!cfg || !rows)
    return <Section title="Speech models on this device" hint={hint}><Empty>Checking what this browser has…</Empty></Section>

  const missing = rows.filter((r) => r.have < r.model.bytes && r.state !== "downloading")
  return (
    <Section title="Speech models on this device" hint={hint}>
      {!cfg.enabled ? (
        <Empty>Speech is off on the server (SPEECH=off), so there is nothing to download.</Empty>
      ) : cfg.fake ? (
        <Empty>Speech is in test mode (SPEECH_FAKE=1): it uses no models.</Empty>
      ) : typeof caches === "undefined" ? (
        <Empty>This browser can&apos;t keep models (no Cache Storage, often a private window). Speech still works, but downloads each time.</Empty>
      ) : !rows.length || rows.every((r) => !r.model.files.length) ? (
        <Empty>This build carries no speech models, or was built before sizes were recorded. Rebuild the web image.</Empty>
      ) : (
        <div className="flex flex-col gap-4">
          {rows.map((r) => (
            <ModelRow key={r.model.id} row={r} onDownload={() => void download(r.model)}
              onCancel={() => aborts.current.get(r.model.id)?.abort()} onRemove={() => void remove(r.model)} />
          ))}
          {cfg.tts.engine === "indus" && (
            <p className="text-xs text-muted-foreground">The voice is Indus Pocket TTS on our server: nothing to download for it.</p>
          )}
          <div className="flex flex-wrap items-center gap-3 text-xs text-muted-foreground">
            {missing.length > 1 && (
              <Button size="sm" onClick={() => missing.forEach((r) => void download(r.model))}>
                <DownloadIcon data-icon="inline-start" />
                Download all ({mb(missing.reduce((a, r) => a + r.model.bytes - r.have, 0))})
              </Button>
            )}
            {usage !== null && <span>This site uses {mb(usage)} of this browser&apos;s storage.</span>}
          </div>
        </div>
      )}
    </Section>
  )
}

function ModelRow({ row, onDownload, onCancel, onRemove }: {
  row: Row; onDownload: () => void; onCancel: () => void; onRemove: () => void
}) {
  const { model: m, have, state } = row
  const full = have >= m.bytes && m.bytes > 0
  const pct = m.bytes ? Math.round((100 * have) / m.bytes) : 0
  const status =
    state === "downloading" ? <Badge variant="secondary">Downloading {pct}%</Badge>
    : state === "error" ? <Badge variant="destructive">Couldn&apos;t download</Badge>
    : full ? <Badge><CheckIcon data-icon="inline-start" />On this device</Badge>
    : have > 0 ? <Badge variant="outline">Partly downloaded</Badge>
    : <Badge variant="outline">Not downloaded</Badge>
  return (
    <div className="flex flex-col gap-2 rounded-md border p-3">
      <div className="flex flex-wrap items-center gap-2">
        <span className="text-sm font-medium">{ROLE[m.role]}</span>
        <span className="text-sm text-muted-foreground">{m.name}</span>
        {status}
        <span className="ml-auto flex gap-2">
          {state === "downloading" ? (
            <Button size="sm" variant="ghost" onClick={onCancel}><XIcon data-icon="inline-start" />Cancel</Button>
          ) : !full ? (
            <Button size="sm" variant="outline" onClick={onDownload}>
              <DownloadIcon data-icon="inline-start" />{have > 0 || state === "error" ? "Resume" : "Download"}
            </Button>
          ) : (
            <Button size="sm" variant="ghost" onClick={onRemove}><Trash2Icon data-icon="inline-start" />Remove</Button>
          )}
        </span>
      </div>
      {!full && (
        <Progress value={pct} aria-label={`${ROLE[m.role]} download`} />
      )}
      <p className="num text-xs text-muted-foreground">
        {full ? `${mb(m.bytes)}, ${m.files.length} files` : `${mb(have)} of ${mb(m.bytes)}`}
        {row.error && <span className="text-destructive"> · {row.error}</span>}
      </p>
    </div>
  )
}
