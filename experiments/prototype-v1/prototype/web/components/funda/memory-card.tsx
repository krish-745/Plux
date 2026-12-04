"use client"

import * as React from "react"
import { CheckIcon, PencilIcon, PlusIcon, Trash2Icon, XIcon } from "lucide-react"
import { toast } from "sonner"

import { Button } from "@/components/ui/button"
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card"
import { Input } from "@/components/ui/input"
import { Item, ItemActions, ItemContent, ItemDescription, ItemGroup, ItemTitle } from "@/components/ui/item"
import { ApiError, del, patch, post, type Memory, type MemoryType } from "@/lib/api"
import { refreshAll } from "@/lib/use-api"

// The four memory types (6.1 memory.py), in the order the Professor reads them.
const TYPES: { v: MemoryType; label: string; hint: string }[] = [
  { v: "about", label: "About you", hint: "background, interests, constraints" },
  { v: "learning", label: "How you learn", hint: "how you like to be taught" },
  { v: "goals", label: "Goals", hint: "targets, deadlines, decisions" },
  { v: "pointers", label: "What you use", hint: "notes, courses, resources" },
]

function why(e: unknown) {
  return e instanceof ApiError ? e.message : "Something went wrong."
}

function MemoryRow({ sid, m }: { sid: string; m: Memory }) {
  const [editing, setEditing] = React.useState(false)
  const [text, setText] = React.useState(m.description)
  const [busy, setBusy] = React.useState(false)

  const save = async () => {
    const description = text.trim()
    if (!description || description === m.description) return setEditing(false)
    setBusy(true)
    try {
      await patch(`students/${sid}/memory/${m.id}`, { description, body: description })
      toast.success("Updated.")
      setEditing(false)
      refreshAll()
    } catch (e) {
      toast.error(`Not saved: ${why(e)}`)
    } finally {
      setBusy(false)
    }
  }

  return (
    <Item size="xs" variant="muted">
      <ItemContent>
        {editing ? (
          <form
            className="flex items-center gap-1.5"
            onSubmit={(e) => {
              e.preventDefault()
              save()
            }}
          >
            <label htmlFor={`mem-${m.id}`} className="sr-only">
              Edit memory
            </label>
            <Input
              id={`mem-${m.id}`}
              value={text}
              onChange={(e) => setText(e.target.value)}
              maxLength={149}
              autoFocus
              className="h-7 text-sm"
              onKeyDown={(e) => e.key === "Escape" && setEditing(false)}
            />
            <Button type="submit" size="icon-sm" variant="ghost" aria-label="Save" disabled={busy}>
              <CheckIcon />
            </Button>
            <Button type="button" size="icon-sm" variant="ghost" aria-label="Cancel" onClick={() => setEditing(false)}>
              <XIcon />
            </Button>
          </form>
        ) : (
          <>
            <ItemTitle className="text-sm font-normal">{m.description}</ItemTitle>
            <ItemDescription className="text-xs">
              {m.source === "professor" ? "the Professor noticed" : "you said"}
            </ItemDescription>
          </>
        )}
      </ItemContent>
      {!editing && (
        <ItemActions>
          <Button
            variant="ghost"
            size="icon-sm"
            aria-label={`Edit: ${m.description}`}
            onClick={() => {
              setText(m.description)
              setEditing(true)
            }}
          >
            <PencilIcon />
          </Button>
          <Button
            variant="ghost"
            size="icon-sm"
            aria-label={`Forget: ${m.description}`}
            onClick={async () => {
              await del(`students/${sid}/memory/${m.id}`)
              toast.success("Forgotten.")
              refreshAll()
            }}
          >
            <Trash2Icon />
          </Button>
        </ItemActions>
      )}
    </Item>
  )
}

export function MemoryCard({ sid, memory }: { sid: string; memory: Memory[] }) {
  const [adding, setAdding] = React.useState(false)
  const [text, setText] = React.useState("")
  const [type, setType] = React.useState<MemoryType>("learning")

  const add = async () => {
    const description = text.trim()
    if (!description) return
    try {
      await post(`students/${sid}/memory`, { type, description, body: description })
      toast.success("Saved.")
      setText("")
      setAdding(false)
      refreshAll()
    } catch (e) {
      toast.error(`Not saved: ${why(e)}`)
    }
  }

  return (
    <Card>
      <CardHeader>
        <CardTitle className="text-base">What the Professor remembers</CardTitle>
        <CardDescription>
          Things you told it, or that it noticed and said so. Never your name, contact details, roll number or grades.
          Edit or forget anything, any time.
        </CardDescription>
      </CardHeader>
      <CardContent className="flex flex-col gap-4">
        {memory.length ? (
          TYPES.filter((t) => memory.some((m) => m.type === t.v)).map((t) => (
            <section key={t.v} className="flex flex-col gap-1" aria-label={t.label}>
              <h3 className="text-xs font-medium text-muted-foreground">{t.label}</h3>
              <ItemGroup className="gap-1">
                {memory
                  .filter((m) => m.type === t.v)
                  .map((m) => (
                    <MemoryRow key={m.id} sid={sid} m={m} />
                  ))}
              </ItemGroup>
            </section>
          ))
        ) : (
          <p className="text-sm text-muted-foreground">
            Nothing yet. Tell the Professor &ldquo;remember that…&rdquo;, or add something here.
          </p>
        )}

        {adding ? (
          <form
            className="flex flex-col gap-2"
            onSubmit={(e) => {
              e.preventDefault()
              add()
            }}
          >
            <label htmlFor="mem-new" className="text-xs font-medium">
              Something the Professor should keep in mind
            </label>
            <Input
              id="mem-new"
              value={text}
              onChange={(e) => setText(e.target.value)}
              maxLength={149}
              placeholder="e.g. I learn best from code before theory"
              autoFocus
            />
            <div className="flex flex-wrap items-center gap-1.5" role="radiogroup" aria-label="Kind of memory">
              {TYPES.map((t) => (
                <Button
                  key={t.v}
                  type="button"
                  size="sm"
                  variant={type === t.v ? "default" : "outline"}
                  role="radio"
                  aria-checked={type === t.v}
                  title={t.hint}
                  onClick={() => setType(t.v)}
                >
                  {t.label}
                </Button>
              ))}
            </div>
            <div className="flex gap-2">
              <Button type="submit" size="sm" disabled={!text.trim()}>
                Save
              </Button>
              <Button type="button" size="sm" variant="ghost" onClick={() => setAdding(false)}>
                Cancel
              </Button>
            </div>
          </form>
        ) : (
          <Button variant="outline" size="sm" className="self-start" onClick={() => setAdding(true)}>
            <PlusIcon aria-hidden /> Add a memory
          </Button>
        )}
      </CardContent>
    </Card>
  )
}
