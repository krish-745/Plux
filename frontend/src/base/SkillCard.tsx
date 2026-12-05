/** A skill you can hold. What it looks like says how far it has been proven, so a card you only claimed never looks like one you earned. */
import Dim from './Dim'
import Icon from './Icon'
import { PROOF_WORD, WEIGHT_WORD, earns, maths, type Proof, type Skill } from './journey'
import { cx } from './cx'
import { useMvp } from '@/mvp/edition'
import CardBack from '@/mvp/CardBack'
import CardFront from '@/mvp/CardFront'
import { DeckFace, OpenFace } from '@/mvp/PlainCard'
import { useTrack } from './store'
import { look } from './look'
import { boardHref } from '@/live/href'

/** /mvp: one small glyph per proof state, drawn like the icon set (24 grid, 1.75 stroke, round caps), always next to its word. */
export function ProofGlyph({ proof }: { proof: Proof }) {
  const ring = <circle cx="12" cy="12" r="8.25" />
  return (
    <svg className="sc-glyph" viewBox="0 0 24 24" width="16" height="16" fill="none" stroke="currentColor" strokeWidth="1.75" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
      {proof === 'new' && ring}
      {proof === 'claimed' && <circle cx="12" cy="12" r="8.25" strokeDasharray="2.5 3" />}
      {proof === 'practising' && (
        <>
          {ring}
          <path d="M12 3.75a8.25 8.25 0 0 1 0 16.5Z" fill="currentColor" stroke="none" />
        </>
      )}
      {proof === 'fading' && (
        <>
          {ring}
          <path d="M12 7.5V12l3 2" />
        </>
      )}
      {proof === 'proven' && (
        <>
          <circle cx="12" cy="12" r="9" fill="currentColor" stroke="none" />
          <path d="m8.25 12.25 2.5 2.5 5-5.25" stroke="var(--sc)" strokeWidth="2" />
        </>
      )}
    </svg>
  )
}

/** Which faces a card wears: 'plain' (the lead's direction, PlainCard.tsx) in the ASCII look, 'classic' elsewhere. */
export type CardStyle = 'plain' | 'classic'
export function useCardStyle(): CardStyle {
  useTrack(look)
  return look.look === 'ascii' ? 'plain' : 'classic'
}

export default function SkillCard({ skill, big, proof, note, style }: { skill: Skill; big?: boolean; proof?: Proof; note?: string; style?: CardStyle }) {
  const shown = proof ?? skill.proof
  const mvp = useMvp()
  const auto = useCardStyle()
  if (mvp && (style ?? auto) === 'plain')
    return big ? (
      <div className="mv-cb-fill">
        <OpenFace skill={skill} proof={shown} />
      </div>
    ) : (
      <div className="mv-cf-fill">
        <DeckFace skill={skill} proof={shown} note={note} as="div" />
      </div>
    )
  /* /mvp (review K5-K7): the small card is the collectible front; opened, it turns over to its back. */
  if (mvp)
    return big ? (
      <div className="mv-cb-fill">
        <CardBack skill={skill} proof={shown} />
      </div>
    ) : (
      <div className="mv-cf-fill">
        <CardFront skill={skill} proof={shown} note={note} as="div" />
      </div>
    )
  return (
    <div className={cx('sc', shown, skill.weight, { big })}>
      <span className="sc-top">
        <span className="sc-pts">
          <Icon name="bolt" bold size={12} />
          {earns(skill)}
        </span>
        <em>{WEIGHT_WORD[skill.weight]}</em>
      </span>
      <span className="sc-art">
        <Dim name={skill.art} size={96} />
      </span>
      <span className="sc-foot">
        <b>{skill.t}</b>
        <small>{note ?? PROOF_WORD[shown]}</small>
      </span>
      {big && (
        <span className="sc-more">
          <span>{skill.ev}</span>
          <span className="sc-sum">{maths(skill)} a check</span>
          {skill.courses.length > 0 && (
            <span className="sc-courses">
              {skill.courses.map((c) => (
                <i key={c.code + c.t}>{c.code}</i>
              ))}
            </span>
          )}
          <a href={boardHref(skill.id)} className="pill small dark sc-go">
            {shown === 'fading' ? 'Review' : shown === 'new' ? 'Start' : 'Practise'}
          </a>
        </span>
      )}
    </div>
  )
}
