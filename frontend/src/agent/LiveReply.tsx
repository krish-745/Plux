/**
 * The real Professor's reply in the sidebar (POST /api/plux/turn), drawn with the chat layer (src/base/chat): the tools
 * it ran in a ToolBox, its words in StreamingText, what it asks drawn as the layer's suggestion row, and its page cites
 * as DocRefs. It only offers: a lesson or a place is a link the student taps, never a move (Professor suggests, student
 * decides). A backend error is one line here, never a made-up answer.
 */
import { useState, type MouseEvent, type ReactNode } from 'react'
import { goPlace } from '@/base/placeNav'
import { placeHref } from '@/base/places'
import MathText from '@/base/MathText'
import { forgetMemory, type LiveMeta, type Remembered, type Show, type Source } from './api'
import type { Turn } from '@/mvp/dock'
import Icon from '@/base/Icon'
import { useTrack } from '@/base/store'
import { DocRef, MemoryNote, RetrievalGroup, RichText, StreamingText, ToolRun, type Doc } from '@/base/chat'
import type { DocKind } from '@/base/chat/parts/types'
import { isStored, isUnsent, notebook, saveTurn } from '@/mvp/notebook'
import { TurnProposals } from './Proposal'
import { stopDeepen } from './agent'

type Live = Extract<Turn, { kind: 'live' }> & LiveMeta

/** The same words as Talk's (VoiceRoom FALLBACK_LABEL), kept here so the dock doesn't load the voice room. */
export const FALLBACK_LINE = 'The model didn’t answer, so this is a stand-in reply.'

const asArray = (v: unknown): unknown[] => (Array.isArray(v) ? v : [])

const KINDS: readonly DocKind[] = ['pdf', 'note', 'slides', 'page', 'web']
/** A backend page cite as a chat doc: its kind when we draw it, a web page when it has a link, else a page. */
export const docOf = (s: Source, i: number): Doc => ({ id: `${i}-${s.label}`, name: s.label, kind: KINDS.find((k) => k === s.kind) ?? (s.url ? 'web' : 'page') })

/** Maths between dollar signs needs RichText (MathText inside); StreamingText takes every other line, and draws one with lines, lists or bold as RichText too. */
const needsMath = (t: string) => /\$|\*\*/.test(t)

/** A link to a place that changes place in-app (goPlace), keeping a real href for a new tab. */
function PlaceLink({ href, children }: { href: string; children: ReactNode }) {
  const go = (e: MouseEvent<HTMLAnchorElement>) => {
    if (e.button !== 0 || e.metaKey || e.ctrlKey || e.shiftKey || e.altKey) return
    e.preventDefault()
    void goPlace(href)
  }
  return <a className="pill small ghosted" href={href} onClick={go}>{children}</a>
}

export function ShowItem({ s }: { s: Show }) {
  if (s.kind === 'lesson' && s.data.card != null)
    return (
      <PlaceLink href={`${placeHref('board')}/${encodeURIComponent(String(s.data.card))}`}>
        <Icon name="board" size={13} /> Open the lesson on the Board
      </PlaceLink>
    )
  if (s.kind === 'cards' || s.kind === 'map')
    return (
      <PlaceLink href={placeHref('map')}>
        <Icon name="map" size={13} /> See {asArray(s.data.ids).length || 'them'} on your plan
      </PlaceLink>
    )
  return null
}

export function Choice({ s, onAsk }: { s: Show; onAsk?: (draft: string) => void }) {
  const opts = asArray(s.data.options).filter((o): o is string => typeof o === 'string')
  return (
    <>
      {typeof s.data.question === 'string' && <MathText text={s.data.question} className="cht-text" />}
      <div className="cht-suggest">
        {opts.map((o) => (
          <button key={o} type="button" className="pill small ghosted" onClick={() => onAsk?.(o)}>
            <MathText text={o} />
          </button>
        ))}
      </div>
    </>
  )
}

/** NB-10: keep this answer in the Notebook, word for word, with the pages it cited. Said "Saved" only once the server holds it. */
function SaveLive({ id, t }: { id: string; t: Live }) {
  const kept = isStored(id)
  const unsent = isUnsent(id)
  return (
    <button type="button" className="pill small ghosted" disabled={kept || unsent} onClick={() => saveTurn({ id, text: t.text, cites: t.sources.map((s) => s.label) })}>
      <Icon name={kept ? 'check' : 'plus'} size={13} /> {kept ? 'Saved' : unsent ? 'Not saved yet' : 'Save to notebook'}
    </button>
  )
}

/** "Plux will remember …" for a memory this turn saved, with Forget (DELETE …/memory/{id}). No restore route, so no Undo. */
function Kept({ m }: { m: Remembered }) {
  const [gone, setGone] = useState(false)
  const forget = () => {
    setGone(true)
    forgetMemory(m.id).catch(() => setGone(false))
  }
  return <MemoryNote memory={{ id: String(m.id), text: m.text, from: 'this chat', at: 0 }} forgotten={gone} onForget={forget} />
}

export default function LiveReply({ t, onAsk, turnId }: { t: Live; onAsk?: (draft: string) => void; turnId?: string }) {
  useTrack(notebook)
  const links = t.shows.filter((s) => s.kind !== 'choice')
  const choices = t.shows.filter((s) => s.kind === 'choice')
  const save = t.state === 'done' && !!turnId && !!t.text && !t.fallback
  /* a main-lane answer that cites none of the student's passages; a restored history turn carries no cites, so no tag */
  const fromModel = t.state === 'done' && !t.fallback && !!t.text && (t.lane ?? 'main') === 'main' && Array.isArray(t.cites) && t.cites.length === 0
  return (
    <>
      {/* The wait before any words is the chat layer's own dots (the thread shows them while a turn runs). */}
      {/* What search_notes read is its own box (the passages, each with its source); the other tools stay in ToolRun. */}
      <ToolRun names={t.reads ? t.tools.filter((n) => n !== 'search_notes') : t.tools} />
      {t.reads && <RetrievalGroup chunks={t.reads} />}
      {t.text &&
        (needsMath(t.text) ? <RichText text={t.text} live={t.state === 'stream'} /> : <StreamingText text={t.text} live={t.state === 'stream'} />)}
      {t.state === 'error' && (
        <p className="cht-text" role="alert">
          <span title={t.error}>Plux couldn’t answer just now. Ask again in a moment.</span>
        </p>
      )}
      {t.fallback && t.state === 'done' && <p className="cht-faint">{FALLBACK_LINE}</p>}
      {fromModel && <p className="cht-faint">Not from your notes</p>}
      {t.state === 'done' && (
        <>
          {(t.remembered ?? []).map((m) => (
            <Kept key={m.id} m={m} />
          ))}
          {choices.map((s, i) => (
            <Choice key={i} s={s} onAsk={onAsk} />
          ))}
          {!t.fallback && <TurnProposals proposals={t.proposals} proposed={t.proposed} />}
          {t.deepening === 'run' && (
            <div className="cht-deep" role="status" aria-live="polite">
              <span className="cht-spin" aria-hidden="true" />
              <span className="cht-shine">Searching your notes more closely… about 5 seconds</span>
              <button type="button" className="pill small ghosted" onClick={() => turnId && stopDeepen(turnId)}>
                Stop searching
              </button>
            </div>
          )}
          {t.deepening === 'done' && <p className="cht-faint">Updated from your notes.</p>}
          {t.deepening === 'same' && <p className="cht-faint">Nothing more in your notes. This answer stands.</p>}
          {(links.length > 0 || save) && (
            <div className="cht-suggest">
              {links.map((s, i) => (
                <ShowItem key={i} s={s} />
              ))}
              {save && <SaveLive id={turnId!} t={t} />}
            </div>
          )}
          {t.sources.length > 0 && (
            <div className="cht-docs" aria-label="Sources">
              {t.sources.map((src, i) => (
                <DocRef key={i} doc={docOf(src, i)} onOpen={src.url ? () => window.open(src.url!, '_blank', 'noreferrer') : undefined} />
              ))}
            </div>
          )}
        </>
      )}
    </>
  )
}
