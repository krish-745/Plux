'use client'
/*
 * A file or note Plux points to: its kind as an icon, the name, where in it, and one action (Open). A file that has
 * moved says so and the action steps aside. `DocRefs` lays several in a wrapping row.
 */
import Icon from '@/base/Icon'
import { cx } from '@/base/cx'
import { KIND } from './words'
import type { Doc } from './types'

export function DocRef({ doc, onOpen, action = 'Open' }: { doc: Doc; onOpen?: (d: Doc) => void; action?: string }) {
  const k = KIND[doc.kind]
  return (
    <div className={cx('cht-pt cht-doc', { 'is-missing': doc.missing })} role="group" aria-label={`${k.word}: ${doc.name}`}>
      <span className="cht-doc-icon" aria-hidden="true">
        <Icon name={doc.missing ? 'alert' : k.icon} size={16} />
      </span>
      <span className="cht-doc-text">
        <b>{doc.name}</b>
        <small>{doc.missing ? 'Moved or deleted' : [k.word, doc.where].filter(Boolean).join(' · ')}</small>
      </span>
      {!doc.missing && onOpen && (
        <button type="button" className="pill small ghosted" onClick={() => onOpen(doc)}>
          {action}
        </button>
      )}
    </div>
  )
}

export function DocRefs({ docs, onOpen }: { docs: readonly Doc[]; onOpen?: (d: Doc) => void }) {
  return (
    <div className="cht-docs">
      {docs.map((d) => (
        <DocRef key={d.id} doc={d} onOpen={onOpen} />
      ))}
    </div>
  )
}
