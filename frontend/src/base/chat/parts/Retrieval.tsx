'use client'
/*
 * What Plux read to answer, in the tool-call box (Box.tsx): "Reading your notes" while it reads (open, the passages
 * landing as rows), "Read 4 passages" once done (folded; tap to see each source, a short excerpt and how close it
 * was, in words). A failure says so with Retry; finding nothing says the answer is general.
 */
import Icon from '@/base/Icon'
import { KIND, MATCH_WORDS } from './words'
import { PartBox } from './Box'
import type { Chunk } from './types'

export type RetrievalState = 'reading' | 'done' | 'error'

export function RetrievalGroup({ chunks, state = 'done', onRetry, onOpen }: { chunks: readonly Chunk[]; state?: RetrievalState; onRetry?: () => void; onOpen?: (c: Chunk) => void }) {
  const n = chunks.length
  if (state === 'error')
    return (
      <PartBox
        className="cht-read is-error"
        icons={['alert']}
        title="Couldn’t read your notes"
        open={false}
        end={
          onRetry && (
            <button type="button" className="pill small ghosted" onClick={onRetry}>
              Retry
            </button>
          )
        }
      />
    )
  if (state === 'done' && n === 0) return <PartBox className="cht-read" icons={['magnifier']} title="Nothing in your notes on this, so the answer is general" open={false} />
  const reading = state === 'reading'
  const sources = new Set(chunks.map((c) => c.source)).size
  return (
    <PartBox
      className="cht-read"
      icons={n ? chunks.map((c) => KIND[c.kind].icon) : ['book']}
      title={reading ? 'Reading your notes' : `Read ${n} ${n === 1 ? 'passage' : 'passages'}`}
      label={reading ? 'Reading your notes' : `Read ${n} passages`}
      shine={reading}
      meta={n ? `${sources} ${sources === 1 ? 'source' : 'sources'}` : undefined}
      open={reading}
    >
      {chunks.map((c) => (
        <li key={c.id} className="cht-prow" data-match={c.match}>
          <Icon name={KIND[c.kind].icon} size={14} className="cht-prow-icon" />
          <span className="cht-prow-text">
            <span className="cht-chunk-src">
              {onOpen ? (
                <button type="button" className="cht-chunk-link" onClick={() => onOpen(c)}>
                  {c.source}
                </button>
              ) : (
                c.source
              )}
              <small>{c.where}</small>
            </span>
            <q className="cht-chunk-text">{c.excerpt}</q>
          </span>
          <span className="cht-chunk-match">{MATCH_WORDS[c.match]}</span>
        </li>
      ))}
    </PartBox>
  )
}
