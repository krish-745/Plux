"use client"

import * as React from "react"
import { PauseIcon, PencilIcon, PinIcon, PinOffIcon, PlayIcon, Trash2Icon } from "lucide-react"
import { toast } from "sonner"

import { Badge } from "@/components/ui/badge"
import { Button } from "@/components/ui/button"
import { Card, CardAction, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card"
import { Input } from "@/components/ui/input"
import { Item, ItemActions, ItemContent, ItemDescription, ItemGroup, ItemTitle } from "@/components/ui/item"
import { api, del, type MemoryList, type MemoryRow } from "@/lib/api"
import { COPY } from "@/lib/copy"
import { refreshAll, useApi } from "@/lib/use-api"

const C = COPY.memory

/** Show the model (PRN-07, YOU-01): every belief with its source, and Edit, Forget, Pin, confirm or reject. */
export function MemoryPanel({ sid }: { sid: string }) {
  const { data, reload } = useApi<MemoryList>(`students/${sid}/memory`)
  const [adding, setAdding] = React.useState("")
  const [showOlder, setShowOlder] = React.useState(false)

  async function act(fn: () => Promise<unknown>, ok?: string) {
    try {
      await fn()
      if (ok) toast.success(ok)
      reload()
      refreshAll()
    } catch (e) {
      toast.error((e as Error).message)
    }
  }

  const post = (path: string, body: unknown = {}) => api(`students/${sid}/memory${path}`, { body })

  return (
    <Card>
      <CardHeader>
        <CardTitle className="text-base">{C.title}</CardTitle>
        <CardDescription>{C.blurb}</CardDescription>
        {data && (
          <CardAction>
            <Button
              size="sm"
              variant="ghost"
              onClick={() => act(() => post("/pause", { on: !data.paused }))}
              aria-pressed={data.paused}
            >
              {data.paused ? <PlayIcon /> : <PauseIcon />} {data.paused ? C.resume : C.pause}
            </Button>
          </CardAction>
        )}
      </CardHeader>
      <CardContent className="flex flex-col gap-3">
        {data?.paused && <p className="text-sm text-muted-foreground">{C.pausedNote}</p>}

        {!!data?.proposed.length && (
          <div className="flex flex-col gap-1">
            <p className="text-sm font-medium">{C.checkTitle}</p>
            <ItemGroup className="gap-1">
              {data.proposed.map((m) => (
                <Item key={m.id} size="xs" variant="outline">
                  <ItemContent>
                    <ItemTitle className="text-sm font-normal">
                      {m.replaces ? `${C.replace} “${m.replaces}” ${C.with} “${m.description}”?` : m.description}
                    </ItemTitle>
                    <ItemDescription className="text-xs">{m.source_label}</ItemDescription>
                  </ItemContent>
                  <ItemActions>
                    <Button size="sm" onClick={() => act(() => post(`/${m.id}/confirm`))}>
                      {C.yes}
                    </Button>
                    <Button size="sm" variant="outline" onClick={() => act(() => post(`/${m.id}/reject`))}>
                      {C.notRight}
                    </Button>
                  </ItemActions>
                </Item>
              ))}
            </ItemGroup>
          </div>
        )}

        {data && data.active.length === 0 && <p className="text-sm text-muted-foreground">{C.empty}</p>}
        {!!data?.active.length && (
          <ItemGroup className="gap-1">
            {data.active.map((m) => (
              <MemoryItem key={m.id} sid={sid} m={m} onDone={() => { reload(); refreshAll() }} />
            ))}
          </ItemGroup>
        )}

        <form
          className="flex gap-2"
          onSubmit={(e) => {
            e.preventDefault()
            const d = adding.trim()
            if (!d) return
            act(() => post("", { type: "about", description: d.slice(0, 150) }), undefined).then(() => setAdding(""))
          }}
        >
          <label htmlFor="memory-add" className="sr-only">
            {C.addPlaceholder}
          </label>
          <Input
            id="memory-add"
            value={adding}
            maxLength={150}
            onChange={(e) => setAdding(e.target.value)}
            placeholder={C.addPlaceholder}
          />
          <Button type="submit" size="sm" disabled={!adding.trim()}>
            {C.add}
          </Button>
        </form>

        {!!data?.older.length && (
          <div className="flex flex-col gap-1">
            <button type="button" className="self-start text-xs underline" onClick={() => setShowOlder((v) => !v)}>
              {C.older} ({data.older.length})
            </button>
            {showOlder &&
              data.older.map((m) => (
                <p key={m.id} className="text-xs text-muted-foreground">
                  {m.description} · {m.status}
                </p>
              ))}
          </div>
        )}

        {!!(data?.active.length || data?.proposed.length) && (
          <Button
            size="sm"
            variant="ghost"
            className="self-start text-destructive"
            onClick={() => {
              if (window.confirm(C.forgetAllConfirm)) act(() => post("/forget-all"), C.forgotten)
            }}
          >
            {C.forgetAll}
          </Button>
        )}
      </CardContent>
    </Card>
  )
}

function MemoryItem({ sid, m, onDone }: { sid: string; m: MemoryRow; onDone: () => void }) {
  const [editing, setEditing] = React.useState(false)
  const [text, setText] = React.useState(m.description)

  async function run(fn: () => Promise<unknown>, ok?: string) {
    try {
      await fn()
      if (ok) toast.success(ok)
      onDone()
    } catch (e) {
      toast.error((e as Error).message)
    }
  }

  return (
    <Item size="xs" variant="muted">
      <ItemContent>
        {editing ? (
          <form
            className="flex gap-2"
            onSubmit={(e) => {
              e.preventDefault()
              run(() => api(`students/${sid}/memory/${m.id}`, { method: "PATCH", body: { description: text.trim(), body: text.trim() } })).then(
                () => setEditing(false)
              )
            }}
          >
            <Input value={text} maxLength={150} onChange={(e) => setText(e.target.value)} aria-label={C.edit} />
            <Button size="sm" type="submit">
              {C.save}
            </Button>
            <Button size="sm" variant="ghost" type="button" onClick={() => setEditing(false)}>
              {C.cancel}
            </Button>
          </form>
        ) : (
          <ItemTitle className="text-sm font-normal">{m.description}</ItemTitle>
        )}
        <ItemDescription className="flex flex-wrap items-center gap-1 text-xs">
          <span>{m.source_label}</span>
          <span>· {C.types[m.type] ?? m.type}</span>
          {m.pinned && <Badge variant="outline">{C.pinned}</Badge>}
        </ItemDescription>
      </ItemContent>
      {!editing && (
        <ItemActions>
          <Button
            variant="ghost"
            size="icon-sm"
            aria-label={`${m.pinned ? C.unpin : C.pin}: ${m.description}`}
            onClick={() => run(() => api(`students/${sid}/memory/${m.id}/pin`, { body: { on: !m.pinned } }))}
          >
            {m.pinned ? <PinOffIcon /> : <PinIcon />}
          </Button>
          <Button variant="ghost" size="icon-sm" aria-label={`${C.edit}: ${m.description}`} onClick={() => setEditing(true)}>
            <PencilIcon />
          </Button>
          <Button
            variant="ghost"
            size="icon-sm"
            aria-label={`${C.forget}: ${m.description}`}
            onClick={() => run(() => del(`students/${sid}/memory/${m.id}`), C.forgotten)}
          >
            <Trash2Icon />
          </Button>
        </ItemActions>
      )}
    </Item>
  )
}
