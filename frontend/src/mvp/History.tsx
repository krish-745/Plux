/** PLAN-06: every change to the plan, newest first, each with its reason. Open one to see where it came from and undo it. */
import { useState } from 'react'
import Icon from '@/base/Icon'
import { cx } from '@/base/cx'
import { useTrack } from '@/base/store'
import { STATE_WORD, TIER_WORD, ago, history, log, redo, undo } from './log'

export default function History() {
  useTrack(log)
  const [open, setOpen] = useState('')
  const list = history()
  return (
    <section className="mv-history" data-req="PLAN-06">
      <p className="muted">How your plan has changed, and why. {list.length} changes so far.</p>
      <ol>
        {list.map((c) => (
          <li key={c.id} className={cx('t-acc', c.state)} data-open={open === c.id ? 'true' : 'false'}>
            <button className="mv-h-row" aria-expanded={open === c.id} onClick={() => setOpen(open === c.id ? '' : c.id)}>
              <span className="mv-h-when">{ago(c.day, log.today)}</span>
              <span className="mv-h-what">
                <b>{c.title}</b>
                <small>{STATE_WORD[c.state]}</small>
              </span>
              <Icon name="chev" size={16} className="mv-h-chev" />
            </button>
            <div className="t-acc-panel">
              <div className="t-acc-panel-inner">
                <dl>
                  <dt>Why</dt>
                  <dd>{c.why}</dd>
                  <dt>Based on</dt>
                  <dd>{c.source}</dd>
                  <dt>Size</dt>
                  <dd>{TIER_WORD[c.tier]}</dd>
                  {c.reason && (
                    <>
                      <dt>You said</dt>
                      <dd>{c.reason}</dd>
                    </>
                  )}
                </dl>
                {(c.state === 'applied' || c.state === 'approved') && c.tier < 3 && (
                  <button className="pill small" onClick={() => undo(c.id)}>
                    <Icon name="undo" size={14} /> Undo
                  </button>
                )}
                {c.state === 'undone' && (
                  <button className="pill small" onClick={() => redo(c.id)}>
                    Put it back
                  </button>
                )}
              </div>
            </div>
          </li>
        ))}
      </ol>
    </section>
  )
}
