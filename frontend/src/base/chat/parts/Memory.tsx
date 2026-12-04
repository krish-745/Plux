'use client'
/*
 * Memory: what Plux keeps about the student, visible and reversible. `MemoryNote` is the line in the conversation
 * ("Plux will remember: …", Forget, then Undo). `MemoryList` is everything it keeps, each line forgettable, with Undo
 * on what was just forgotten. Nothing is asked first: forgetting is one tap and one tap back.
 */
import Icon from '@/base/Icon'
import { cx } from '@/base/cx'
import { whenWords } from './words'
import type { Memory } from './types'

export function MemoryNote({ memory, forgotten = false, onForget, onUndo }: { memory: Memory; forgotten?: boolean; onForget?: (m: Memory) => void; onUndo?: (m: Memory) => void }) {
  return (
    <div className={cx('cht-pt cht-mem', { forgotten })} role="status">
      <span className="cht-mem-mark" aria-hidden="true">
        <Icon name={forgotten ? 'undo' : 'bulb'} size={15} />
      </span>
      <p className="cht-mem-text">
        {forgotten ? (
          'Forgotten. Plux won’t use this again.'
        ) : (
          <>
            <span className="cht-mem-lead">Plux will remember</span> {memory.text}
          </>
        )}
      </p>
      {forgotten
        ? onUndo && (
            <button type="button" className="pill small ghosted" onClick={() => onUndo(memory)}>
              Undo
            </button>
          )
        : onForget && (
            <button type="button" className="pill small ghosted" onClick={() => onForget(memory)}>
              Forget
            </button>
          )}
    </div>
  )
}

export function MemoryList({ memories, forgotten = [], now, onForget, onUndo, loading }: { memories: readonly Memory[]; forgotten?: readonly string[]; now: number; onForget?: (m: Memory) => void; onUndo?: (m: Memory) => void; loading?: boolean }) {
  const kept = memories.filter((m) => !forgotten.includes(m.id)).length
  return (
    <section className="cht-pt cht-mems" aria-label="What Plux remembers" aria-busy={loading}>
      <header className="cht-mems-head">
        <h4>What Plux remembers</h4>
        {!loading && memories.length > 0 && <span className="cht-calls-meta">{kept === 1 ? '1 thing' : `${kept} things`}</span>}
      </header>
      {loading ? (
        <p className="cht-part-empty">
          <i className="cht-spin" aria-hidden="true" /> Getting what Plux remembers
        </p>
      ) : memories.length === 0 ? (
        <p className="cht-part-empty">Nothing yet. When Plux keeps something about you, it says so in the chat and it shows up here.</p>
      ) : (
        <ul className="cht-mems-list">
          {memories.map((m) => {
            const gone = forgotten.includes(m.id)
            return (
              <li key={m.id} className={cx({ forgotten: gone })}>
                <span className="cht-mems-text">
                  <span>{gone ? 'Forgotten' : m.text}</span>
                  <small>{gone ? m.text : `${m.from} · ${whenWords(m.at, now)}`}</small>
                </span>
                {gone ? (
                  onUndo && (
                    <button type="button" className="pill small ghosted" onClick={() => onUndo(m)}>
                      Undo
                    </button>
                  )
                ) : (
                  onForget && (
                    <button type="button" className="ghost cht-ghost-sm" aria-label={`Forget: ${m.text}`} onClick={() => onForget(m)}>
                      <Icon name="trash" size={15} />
                    </button>
                  )
                )}
              </li>
            )
          })}
        </ul>
      )}
    </section>
  )
}
