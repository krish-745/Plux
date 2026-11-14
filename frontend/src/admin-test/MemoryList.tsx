/**
 * What the Professor remembers about a student, Claude-style: one fact per memory, four types. The student can see,
 * add, edit and delete every one; the server refuses names, contact details, roll numbers and grades.
 */
import { useState } from 'react'
import { api, type MemoryType, type StudentMemory } from './api'
import s from './admin-test.module.css'

const TYPE_LABEL: Record<MemoryType, string> = {
  about: 'About you',
  learning: 'How you like to learn',
  goals: 'Goals and plans',
  pointers: 'Pointers'
}

export default function MemoryList({ sid, memories, onChange }: { sid: string; memories: StudentMemory[]; onChange: () => void }) {
  const [editing, setEditing] = useState<number | null>(null)
  const [draft, setDraft] = useState('')
  const [type, setType] = useState<MemoryType>('learning')
  const [text, setText] = useState('')
  const [error, setError] = useState<string | null>(null)

  async function run(fn: () => Promise<unknown>) {
    setError(null)
    try {
      await fn()
      onChange()
    } catch (e) {
      setError((e as Error).message)
    }
  }

  return (
    <div className={s.detail}>
      {memories.length === 0 && <p className={s.muted}>Nothing remembered yet.</p>}
      {(Object.keys(TYPE_LABEL) as MemoryType[]).map((t) => {
        const list = memories.filter((m) => m.type === t)
        if (!list.length) return null
        return (
          <div key={t}>
            <h4>{TYPE_LABEL[t]}</h4>
            <ul className={s.nodeList}>
              {list.map((m) => (
                <li key={m.id} className={s.nodeItem}>
                  {editing === m.id ? (
                    <>
                      <input value={draft} onChange={(e) => setDraft(e.target.value)} aria-label="Edit memory" />
                      <button
                        className={s.secondary}
                        onClick={() =>
                          void run(async () => {
                            await api.memoryEdit(sid, m.id, { description: draft, body: draft })
                            setEditing(null)
                          })
                        }
                      >
                        Save
                      </button>
                      <button className={s.secondary} onClick={() => setEditing(null)}>
                        Cancel
                      </button>
                    </>
                  ) : (
                    <>
                      <span>{m.description}</span>
                      <span className={s.nodeMeta}>
                        {m.name} · by {m.source === 'professor' ? 'the Professor' : 'the student'} ·{' '}
                        {new Date(m.updated_at).toLocaleString()}
                      </span>
                      {m.body !== m.description && <span className={s.nodeMeta}>{m.body}</span>}
                      <button
                        className={s.linkBtn}
                        onClick={() => {
                          setEditing(m.id)
                          setDraft(m.description)
                        }}
                      >
                        Edit
                      </button>
                      <button className={s.linkBtn} onClick={() => void run(() => api.memoryDelete(sid, m.id))}>
                        Delete
                      </button>
                    </>
                  )}
                </li>
              ))}
            </ul>
          </div>
        )
      })}
      <form
        className={s.searchRow}
        onSubmit={(e) => {
          e.preventDefault()
          if (!text.trim()) return
          void run(async () => {
            await api.memoryAdd(sid, { type, description: text.trim() })
            setText('')
          })
        }}
      >
        <select value={type} onChange={(e) => setType(e.target.value as MemoryType)} aria-label="Memory type">
          {(Object.keys(TYPE_LABEL) as MemoryType[]).map((t) => (
            <option key={t} value={t}>
              {TYPE_LABEL[t]}
            </option>
          ))}
        </select>
        <input value={text} onChange={(e) => setText(e.target.value)} placeholder="Add something to remember, as the student" />
        <button className={s.secondary} disabled={!text.trim()}>
          Add
        </button>
      </form>
      {error && <p className={s.error}>{error}</p>}
    </div>
  )
}
