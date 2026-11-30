/**
 * "Also waiting" (R-227, §3.14): one line with counts under the next step, each count a way in. A zero is left out;
 * when everything is zero the line says so once. Background emphasis: it never competes with the step.
 */
import { Fragment } from 'react'
import { useTrack } from '@/base/store'
import { log, openChanges } from '../log'
import { deckLeft, openTodos, today } from './store'

export default function AlsoWaiting() {
  useTrack(today, log)
  const items = [
    { n: deckLeft(), one: 'card in your deck', many: 'cards in your deck', href: '#today/deck' },
    { n: openTodos().length, one: 'to-do', many: 'to-dos', href: '#today/coming' },
    { n: openChanges().length, one: 'change', many: 'changes', href: '#today/changes' }
  ].filter((x) => x.n > 0)
  return (
    <nav className="aw" aria-label="Also waiting" data-req="R-227">
      <span className="aw-lead">Also waiting</span>
      {items.length ? (
        items.map((x, i) => (
          <Fragment key={x.href}>
            {i > 0 && (
              <i className="aw-dot" aria-hidden="true">
                ·
              </i>
            )}
            <a className="aw-link" href={x.href}>
              <b>{x.n}</b> {x.n === 1 ? x.one : x.many}
            </a>
          </Fragment>
        ))
      ) : (
        <span className="aw-none">Nothing. The day is clear.</span>
      )}
    </nav>
  )
}
