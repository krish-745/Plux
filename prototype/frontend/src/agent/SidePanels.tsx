/**
 * The sidebar's two other views, drawn with the chat layer's parts: the student's past chats with Plux (ThreadList,
 * GET /api/students/{sid}/threads) and what Plux keeps about them (MemoryList, GET …/memory, Forget is DELETE
 * …/memory/{id}). Both read the backend each time they open; a failure is one line, never sample data.
 */
import { useEffect, useState } from 'react'
import { MemoryList, ThreadList, type ThreadInfo } from '@/base/chat'
import type { Memory } from '@/base/chat/parts/types'
import { agent, clearAgent, openChat } from './agent'
import { forgetMemory, listChats, listMemories, type ApiThread } from './api'

const at = (s?: string | null) => (s ? Date.parse(s) || undefined : undefined)

/** A stored chat as a list row. Its title is the student's first line (threads.set_title_if_empty). */
export const chatRow = (t: ApiThread): ThreadInfo => ({
  id: t.id,
  title: t.title?.trim() || 'Chat with Plux',
  last: t.turns ? `${Math.ceil(t.turns / 2)} ${t.turns > 2 ? 'questions' : 'question'}` : 'No messages yet',
  at: at(t.last_turn_at)
})

export function PastChats({ onDone }: { onDone: () => void }) {
  const [rows, setRows] = useState<ThreadInfo[] | null>(null)
  const [failed, setFailed] = useState(false)
  useEffect(() => {
    listChats()
      .then((r) => setRows(r.filter((t) => (t.turns ?? 0) > 0).map(chatRow)))
      .catch(() => setFailed(true))
  }, [])
  if (failed) return <p className="cht-part-empty ag-panel-note">Couldn’t get your past chats just now.</p>
  return (
    <div className="ag-panel">
      <ThreadList
        threads={rows ?? []}
        current={agent.threadId ?? undefined}
        now={Date.now()}
        loading={!rows}
        archivable={false}
        emptyText="No past chats yet. What you ask Plux on the record shows here."
        onNew={() => (clearAgent(), onDone())}
        onSwitch={(id) => {
          openChat(id)
            .then(onDone)
            .catch(() => setFailed(true))
        }}
      />
    </div>
  )
}

export function Remembers() {
  const [mems, setMems] = useState<Memory[] | null>(null)
  const [gone, setGone] = useState<string[]>([])
  const [failed, setFailed] = useState(false)
  useEffect(() => {
    listMemories()
      .then((r) => setMems((r.active ?? []).map((m) => ({ id: String(m.id), text: m.description || m.name, from: 'Plux', at: at(m.created_at) ?? 0 }))))
      .catch(() => setFailed(true))
  }, [])
  if (failed) return <p className="cht-part-empty ag-panel-note">Couldn’t get what Plux remembers just now.</p>
  return (
    <div className="ag-panel">
      <MemoryList
        memories={mems ?? []}
        loading={!mems}
        forgotten={gone}
        now={Date.now()}
        onForget={(m) => {
          setGone((g) => [...g, m.id])
          forgetMemory(Number(m.id)).catch(() => setGone((g) => g.filter((x) => x !== m.id)))
        }}
      />
    </div>
  )
}
