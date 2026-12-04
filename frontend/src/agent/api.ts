import { get, post, sid } from '@/api/client'

export interface PluxReply {
  text: string
  threadId?: string
  fallback?: boolean
}

/** Read the text events from Plux's streaming turn endpoint. */
export async function pluxTurn(text: string, sessionId?: string): Promise<PluxReply> {
  const response = await fetch('/api/plux/turn', {
    method: 'POST',
    headers: { 'content-type': 'application/json' },
    body: JSON.stringify({ student_id: sid(), text, session_id: sessionId, page: { screen: 'talk' }, lane: 'main' })
  })
  if (!response.ok) throw new Error(`Plux turn failed: ${response.status}`)
  const raw = await response.text()
  let textOut = ''
  let threadId: string | undefined
  let fallback = false
  for (const line of raw.split(/\r?\n/)) {
    if (!line.startsWith('data:')) continue
    try {
      const event = JSON.parse(line.slice(5).trim()) as { type?: string; delta?: string; fallback?: boolean; thread_id?: string }
      if (event.type === 'text') textOut += event.delta ?? ''
      if (event.type === 'done') {
        fallback = Boolean(event.fallback)
        threadId = event.thread_id
      }
    } catch {
      // Ignore malformed stream records and let the scripted fallback answer.
    }
  }
  if (!textOut.trim()) throw new Error('Plux returned no text')
  return { text: textOut.trim(), threadId, fallback }
}

export interface ThreadSummary { id: string; title?: string | null; status?: string; turns?: number }
export const listTalkThreads = () => get<ThreadSummary[]>(`/api/students/${encodeURIComponent(sid())}/threads?kind=dock`)
export const openTalkThread = () => post<{ id: string }>(`/api/students/${encodeURIComponent(sid())}/threads`, { kind: 'dock' })

