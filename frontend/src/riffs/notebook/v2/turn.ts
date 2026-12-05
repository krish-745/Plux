/*
 * NB-01, NB-10: saving what Plux said in the dock. A saved turn becomes ONE block: kind `citation` if the turn cited class
 * notes, `text` if not; author "saved word for word"; source is the turn id; the turn's citations come with it. Code files it
 * under the first skill the turn retrieved; with none it goes to Loose. A side answer (/btw) is saved the same way.
 */
import { SKILLS, type Blk, type BookId } from './data'

export interface PluxTurn {
  id: string
  text: string
  /** Class-note ids the turn cited, in the order it cited them. */
  cites: string[]
  /** Skills the turn retrieved from, first retrieved first. */
  skills: string[]
  /** A /btw side answer. */
  side?: boolean
}

export function turnToBlk(t: PluxTurn, home: BookId = 'ds'): Omit<Blk, 'at' | 'fresh'> {
  const skill = t.skills[0] ?? null
  const course = skill ? SKILLS.find((s) => s.id === skill)?.course ?? null : null
  const b: Omit<Blk, 'at' | 'fresh'> = {
    id: `turn-${t.id}`,
    kind: t.cites.length ? 'citation' : 'text',
    src: t.id,
    skill,
    home: course ?? home,
    by: 'saved',
    text: t.text,
    from: t.side ? '/btw side question · just now' : 'Plux, in the dock · word for word',
  }
  if (t.cites.length) {
    b.cite = t.cites[0]
    b.cites = [...t.cites]
  }
  return b
}
