/**
 * The real Professor's reply in the sidebar (POST /api/plux/turn): the words as they stream, the tools it ran, what
 * it asks drawn next to the words (`show` events), and its page cites. It only offers: a lesson or a place is a link
 * the student taps, never a move (Professor suggests, student decides). A backend error is one line here, never a
 * made-up answer.
 */
import MathText from '@/base/MathText'
import type { Show } from './api'
import type { Turn } from '@/mvp/dock'
import Icon from '@/base/Icon'
import { useTrack } from '@/base/store'
import { isStored, isUnsent, notebook, saveTurn } from '@/mvp/notebook'

type Live = Extract<Turn, { kind: 'live' }>

const TOOL_WORD: Record<string, string> = {
  search_notes: 'Reading your notes',
  show_cards: 'Reading your cards',
  show_lesson: 'Finding a board lesson',
  propose_change: 'Drafting a plan change',
  start_check: 'Starting a check',
  recall: 'Recalling what you told me',
  remember: 'Noting what you told me',
  update_profile: 'Updating your profile'
}
const toolWord = (n: string) => TOOL_WORD[n] ?? `${n.replace(/_/g, ' ').replace(/^./, (c) => c.toUpperCase())}`

const asArray = (v: unknown): unknown[] => (Array.isArray(v) ? v : [])

function ShowItem({ s, onAsk }: { s: Show; onAsk?: (draft: string) => void }) {
  if (s.kind === 'lesson' && s.data.card != null)
    return (
      <a className="pill small ghosted" href={`#board/${String(s.data.card)}`}>
        Open the lesson on the Board
      </a>
    )
  if (s.kind === 'cards' || s.kind === 'map')
    return (
      <a className="pill small ghosted" href="#map">
        See {asArray(s.data.ids).length || 'them'} on your plan
      </a>
    )
  if (s.kind === 'choice') {
    const opts = asArray(s.data.options).filter((o): o is string => typeof o === 'string')
    return (
      <div className="fa-choice">
        {typeof s.data.question === 'string' && <MathText text={s.data.question} className="mv-reply-text" />}
        <div className="vr-start">
          {opts.map((o) => (
            <button key={o} type="button" className="pill small ghosted" onClick={() => onAsk?.(o)}>
              <MathText text={o} />
            </button>
          ))}
        </div>
      </div>
    )
  }
  return null
}

/** NB-10: keep this answer in the Notebook, word for word, with the pages it cited. Said "Saved" only once the server holds it. */
function SaveLive({ id, t }: { id: string; t: Live }) {
  const kept = isStored(id)
  const unsent = isUnsent(id)
  return (
    <div className="mv-acts">
      <button type="button" className="pill small ghosted" disabled={kept || unsent} onClick={() => saveTurn({ id, text: t.text, cites: t.sources.map((s) => s.label) })}>
        <Icon name={kept ? 'check' : 'plus'} size={13} /> {kept ? 'Saved' : unsent ? 'Not saved yet' : 'Save to notebook'}
      </button>
    </div>
  )
}

export default function LiveReply({ t, onAsk, turnId }: { t: Live; onAsk?: (draft: string) => void; turnId?: string }) {
  useTrack(notebook)
  return (
    <>
      {t.state === 'wait' && (
        <p className="fa-tool" role="status">
          <span className="ui-status" data-state="working" aria-hidden="true" />
          Thinking it through
        </p>
      )}
      {t.tools.map((n, i) => (
        <p key={`${n}-${i}`} className="fa-tool" role="status">
          {toolWord(n)}
        </p>
      ))}
      {t.text && <MathText text={t.text} className="mv-reply-text fa-stream" />}
      {t.state === 'error' && (
        <p className="mv-reply-text" role="alert">
          Plux couldn’t answer just now ({t.error}). Ask again in a moment.
        </p>
      )}
      {t.fallback && t.state === 'done' && <small className="fa-madeby">Plux is on a stand-in line right now.</small>}
      {t.state === 'done' && turnId && t.text && !t.fallback && <SaveLive id={turnId} t={t} />}
      {t.state === 'done' && (t.shows.length > 0 || t.sources.length > 0) && (
        <div className="fa-made">
          {t.shows.map((s, i) => (
            <ShowItem key={i} s={s} onAsk={onAsk} />
          ))}
          {t.sources.length > 0 && (
            <div className="vr-start" aria-label="Sources">
              {t.sources.map((s, i) =>
                s.url ? (
                  <a key={i} className="pill small ghosted" href={s.url} target="_blank" rel="noreferrer">
                    {s.label}
                  </a>
                ) : (
                  <span key={i} className="pill small ghosted">
                    {s.label}
                  </span>
                )
              )}
            </div>
          )}
        </div>
      )}
    </>
  )
}
