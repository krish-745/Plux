/**
 * A plan change Plux proposed, under its reply: what changes in plain words, then Approve or Not now. Plux only
 * proposes; the student's tap decides, through the same proposals routes as the plan's own card. Approve tells the
 * place on screen to read its plan again (api/planChanged), so the move shows at once.
 */
import { useEffect, useState } from 'react'
import Icon from '@/base/Icon'
import { planChanged } from '@/api/planChanged'
import { approveProposal, declineProposal, openProposals, type ProposalCard } from './api'

const WD = ['Sun', 'Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat']
const MO = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec']
const ymd = (iso: string) => {
  const [y, m, d] = iso.split('-').map(Number)
  return { w: WD[new Date(Date.UTC(y!, m! - 1, d!)).getUTCDay()]!, d: d!, m: MO[m! - 1]! }
}
/** "Sat 24 Oct" (a calendar date, read the same in every time zone) */
export const dayWords = (iso: string) => {
  const t = ymd(iso)
  return `${t.w} ${t.d} ${t.m}`
}
/** "Fri 23", for the days the study moves to */
const dayShort = (iso: string) => {
  const t = ymd(iso)
  return `${t.w} ${t.d}`
}
/** minutes as the plan writes them: 45 min, 1 h, 1 h 3 */
export const minWords = (m: number) => (m < 60 ? `${m} min` : `${Math.floor(m / 60)} h${m % 60 ? ` ${m % 60}` : ''}`)
const and = (xs: string[]) => (xs.length < 2 ? xs.join('') : `${xs.slice(0, -1).join(', ')} and ${xs.at(-1)}`)
const str = (v: unknown) => (typeof v === 'string' ? v : '')
const num = (v: unknown) => (typeof v === 'number' ? v : 0)

/** What the proposal changes, in the student's words: a title line and the detail under it. */
export function proposalWords(p: ProposalCard): { title: string; note?: string } {
  if (p.kind === 'busy_day') {
    const b = p.busy
    const on = b?.on ?? str(p.payload?.date)
    const label = b?.label ?? (str(p.payload?.label) || 'something else')
    const free = b?.minutes_free ?? num(p.payload?.minutes_free)
    const day = on ? dayWords(on) : 'That day'
    const title = free ? `Only ${minWords(free)} of study on ${day}, for ${label}` : `${day} kept free for ${label}`
    if (!b) return { title, note: p.reason || undefined }
    const to = b.moved_to.filter((m) => m.minutes > 0).map((m) => dayShort(m.on))
    return { title, note: b.freed && to.length ? `${minWords(b.freed)} of study moves to ${and(to)}` : 'No study was planned there, so nothing moves' }
  }
  const pv = p.preview ?? {}
  const parts = [
    pv.added?.length ? `Adds ${and(pv.added)}` : '',
    pv.removed?.length ? `Drops ${and(pv.removed)}` : '',
    pv.moved?.length ? `Moves ${and(pv.moved)}` : '',
    pv.week_changes ? `${pv.week_changes} ${pv.week_changes === 1 ? 'change' : 'changes'} to this week` : ''
  ].filter(Boolean)
  if (p.kind === 'change_goal') return { title: 'Switch your goal', note: p.reason || parts.join(' · ') || undefined }
  return { title: p.reason || 'A change to your plan', note: parts.join(' · ') || undefined }
}

type Phase = 'open' | 'applied' | 'declined' | 'refused'
/* the student's answer per proposal, so a redrawn sidebar keeps it */
const answered = new Map<number, { phase: Phase; why?: string }>()
const first = (p: ProposalCard): Phase => (p.applied || p.status === 'applied' ? 'applied' : p.status && p.status !== 'proposed' ? 'refused' : 'open')

export function ProposalCardView({ p }: { p: ProposalCard }) {
  const [state, setState] = useState(() => answered.get(p.id) ?? { phase: first(p) })
  const [busy, setBusy] = useState(false)
  const set = (s: { phase: Phase; why?: string }) => (answered.set(p.id, s), setState(s))
  const { title, note } = proposalWords(p)
  const approve = async () => {
    setBusy(true)
    try {
      const r = await approveProposal(p.id)
      if (r.status === 'applied') {
        set({ phase: 'applied' })
        planChanged()
      } else set({ phase: 'refused', why: (r as { blocked_by?: string }).blocked_by })
    } catch {
      /* the card stays open: the student can answer again */
    } finally {
      setBusy(false)
    }
  }
  const decline = async () => {
    try {
      await declineProposal(p.id)
      set({ phase: 'declined' })
    } catch {
      /* the card stays open: the student can answer again */
    }
  }
  return (
    <section className="cht-card cht-proposal" aria-label={title}>
      <h4>{title}</h4>
      {note && <p className="cht-card-note">{note}</p>}
      {state.phase === 'open' ? (
        <div className="cht-card-foot">
          {/* one main action: Approve; Not now stays quiet beside it */}
          <button type="button" className="pill small accent" disabled={busy} aria-busy={busy || undefined} onClick={() => void approve()}>
            {busy ? 'Moving your week' : 'Approve'}
          </button>
          <button type="button" className="pill small ghosted" disabled={busy} onClick={() => void decline()}>
            Not now
          </button>
        </div>
      ) : (
        <p className="cht-steps-done" role="status">
          <span className="cht-tick" aria-hidden="true">
            <Icon name={state.phase === 'applied' ? 'check' : 'close'} size={12} />
          </span>
          {state.phase === 'applied' ? 'Done. Your plan has moved.' : state.phase === 'declined' ? 'Left as it was.' : state.why ? `This can’t go through now: ${state.why}` : 'This can’t go through any more.'}
        </p>
      )}
    </section>
  )
}

/**
 * The proposals a done turn carries; when its stream named none but propose_change ran, the newest open one from
 * GET …/proposals (one card per turn, as the Professor shows).
 */
export function TurnProposals({ proposals, proposed }: { proposals?: ProposalCard[]; proposed?: boolean }) {
  const carried = proposals ?? []
  const [read, setRead] = useState<ProposalCard[]>([])
  const look = proposed && carried.length === 0
  useEffect(() => {
    if (!look) return
    let alive = true
    openProposals()
      .then((list) => alive && setRead(list.length ? [list.at(-1)!] : []))
      .catch(() => {})
    return () => {
      alive = false
    }
  }, [look])
  const shown = carried.length ? carried : read
  return (
    <>
      {shown.map((p) => (
        <ProposalCardView key={p.id} p={p} />
      ))}
    </>
  )
}
