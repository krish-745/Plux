/** PLAN-06: every change to the plan, newest first, each with its reason. Open one to see where it came from and undo it. */
import { useState } from 'react'
import Icon from '@/base/Icon'
import { cx } from '@/base/cx'
import { useTrack } from '@/base/store'
import { NOT_THIS, STATE_WORD, TIER_WORD, ago, approve, decline, history, log, redo, undo } from './log'

export default function History() {
  useTrack(log)
  const [open, setOpen] = useState('')
  const list = history()
  return (
    <section className="mv-history" data-req="PLAN-06">
      <p className="muted">{list.length} changes so far.</p>
      <ol>
        {list.map((c) => (
          <li key={c.id} className={cx('t-acc', c.state)} data-open={open === c.id ? 'true' : 'false'}>
            <div className="mv-h-line">
              <button className="mv-h-row" aria-expanded={open === c.id} onClick={() => setOpen(open === c.id ? '' : c.id)}>
                <span className="mv-h-when">{ago(c.day, log.today)}</span>
                <span className="mv-h-what">
                  <b>{c.title}</b>
                  <small>{STATE_WORD[c.state]}</small>
                </span>
                <Icon name="chev" size={16} className="mv-h-chev" />
              </button>
              {/* Review P7: a change waiting for the student is approved right here, without leaving the list. */}
              {c.state === 'proposed' && (
                <button className="pill small paper mv-h-approve" onClick={() => approve(c.id)}>
                  <Icon name="check" size={14} /> Approve
                </button>
              )}
            </div>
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
                {c.state === 'proposed' && (
                  <div className="mv-h-not" role="group" aria-label="Not this, because">
                    <span>Not this, because</span>
                    {NOT_THIS.map((r) => (
                      <button key={r} className="pill small" onClick={() => decline(c.id, r)}>
                        {r}
                      </button>
                    ))}
                  </div>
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
