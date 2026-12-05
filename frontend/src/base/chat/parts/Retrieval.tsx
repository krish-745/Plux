'use client'
/*
 * What Plux read to answer, as a tool call (tools.tsx ToolBox and ToolRow, so it reads as the same family): "Reading
 * your notes" while it reads (open, passages landing as rows), "Read 4 passages" once done (folded; a row per passage,
 * its source, the excerpt and how close it was, in words; each row's own chevron shows where and what). A failure is a
 * row with Retry; finding nothing says the answer is general.
 */
import { ToolBox, ToolRow } from '../tools'
import { KIND, MATCH_WORDS } from './words'
import type { Chunk } from './types'

export type RetrievalState = 'reading' | 'done' | 'error'

export function RetrievalGroup({ chunks, state = 'done', onRetry }: { chunks: readonly Chunk[]; state?: RetrievalState; onRetry?: () => void }) {
  const n = chunks.length
  if (state === 'error')
    return (
      <div className="cht-pt cht-read">
        <ToolBox icons={['alert']} title="Couldn’t read your notes" bad={1} open>
          <ToolRow
            icon="notes"
            label="Reading your notes didn’t work"
            note="Your notes are still there. Try again."
            state="failed"
            request={{ looked_in: 'Your notes' }}
            actions={
              onRetry && (
                <button type="button" className="pill small ghosted" onClick={onRetry}>
                  Retry
                </button>
              )
            }
          />
        </ToolBox>
      </div>
    )
  if (state === 'done' && n === 0)
    return (
      <div className="cht-pt cht-read">
        <ToolBox icons={['magnifier']} title="Read your notes" open={false}>
          <ToolRow icon="magnifier" label="Nothing in your notes on this" note="So the answer is general." state="done" request={{ looked_in: 'Your notes' }} result={{ found: 'Nothing' }} />
        </ToolBox>
      </div>
    )
  const reading = state === 'reading'
  return (
    <div className="cht-pt cht-read">
      <ToolBox icons={n ? chunks.map((c) => KIND[c.kind].icon) : ['book']} title={reading ? 'Reading your notes' : `Read ${n} ${n === 1 ? 'passage' : 'passages'}`} shine={reading} open={reading}>
        {chunks.map((c) => (
          <ToolRow
            key={c.id}
            icon={KIND[c.kind].icon}
            label={c.source}
            note={`“${c.excerpt}”`}
            meta={MATCH_WORDS[c.match]}
            state="done"
            request={{ source: c.source, where: c.where }}
            result={c.excerpt}
          />
        ))}
      </ToolBox>
    </div>
  )
}
