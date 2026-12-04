/**
 * #dev/cards: every card's chalk drawing in each proof state, and one card at rest, on hover, on focus and pressed,
 * so the art can be reviewed before it goes on every card surface (review K1-K4). Dev only: it needs ?dev.
 */
import { NAMES, PROOF_WORD, journey, type PersonaId, type Proof } from '@/base/journey'
import ChalkArt from './ChalkArt'
import CardFront from './CardFront'
import CardBack from './CardBack'
import ProvenReveal from './ProvenReveal'
import { DeckFace, OpenFace } from './PlainCard'
import { ART } from './cardArt'

const STATES: Proof[] = ['new', 'claimed', 'practising', 'proven', 'fading']

export default function CardsReview() {
  if (!new URLSearchParams(location.search).has('dev')) return <main className="mv-review"><p>Open this page with ?dev.</p></main>
  const skills = (id: PersonaId) => journey.personas[id].branches.flatMap((b) => [...b.skills, b.more])
  const tree = skills('sde').find((s) => s.id === 'bst')!
  const locked = skills('sde').find((s) => s.id === 'balancing')!
  return (
    <main className="mv-review">
      <h1>Card art</h1>
      <p>Each card is drawn the way the Board draws its idea. The proof state changes the drawing: dashed until started, half drawn while practising, one piece filled once proven, faded when a review is due.</p>

      <h2>New: plain cards next to the current ones</h2>
      <p>The lead's direction (2026-11-30): the card in a slot is its tint, a paper frame and its own devault loop (hover a new card to play it). The open card is centred words above the same loop. Each pair is new on the left, current on the right. The new faces are what the ASCII look shows across the app.</p>
      <div className="mv-rv-row">
        {[...STATES.map((p) => ({ s: tree, p, label: PROOF_WORD[p] })), { s: locked, p: 'new' as Proof, label: 'Locked' }].map(({ s, p, label }) => (
          <figure key={label} className="mv-rv-pair">
            <span>
              <DeckFace skill={s} proof={p} />
              <CardFront skill={s} proof={p} />
            </span>
            <figcaption>{label}</figcaption>
          </figure>
        ))}
      </div>
      <div className="mv-rv-row">
        {[
          { s: skills('sde').find((x) => x.id === 'arrays')!, p: 'proven' as Proof },
          { s: tree, p: 'practising' as Proof },
          { s: locked, p: 'new' as Proof }
        ].map(({ s, p }) => (
          <figure key={s.id} className="mv-rv-pair">
            <span>
              <div className="mv-rv-open">
                <OpenFace skill={s} proof={p} />
              </div>
              <div className="mv-rv-open">
                <CardBack skill={s} proof={p} />
              </div>
            </span>
            <figcaption>Opened · {s.price ? 'Locked' : PROOF_WORD[p]}</figcaption>
          </figure>
        ))}
      </div>

      <h2>Every art, plain, in every state</h2>
      <p>All {ART.length} devault loops on each tint, so a badly placed or noisy one shows. Hover a card to play its loop.</p>
      <table className="mv-rv-grid pc-sheet">
        <thead>
          <tr>
            <td />
            {STATES.map((p) => (
              <th key={p} scope="col">{PROOF_WORD[p]}</th>
            ))}
            <th scope="col">Locked</th>
          </tr>
        </thead>
        <tbody>
          {ART.map((a) => {
            const s = { ...tree, id: `art-${a}`, art: a, price: undefined }
            return (
              <tr key={a}>
                <th scope="row">{a}</th>
                {STATES.map((p) => (
                  <td key={p}>
                    <DeckFace skill={s} proof={p} />
                  </td>
                ))}
                <td>
                  <DeckFace skill={{ ...s, price: 120 }} proof="new" />
                </td>
              </tr>
            )
          })}
        </tbody>
      </table>

      <h2>One card: rest, hover, focus, press</h2>
      <div className="mv-rv-row">
        {(['rest', 'hover', 'focus', 'press'] as const).map((f) => (
          <figure key={f}>
            <CardFront skill={tree} proof="practising" force={f === 'rest' ? undefined : f} />
            <figcaption>{f[0]!.toUpperCase() + f.slice(1)}</figcaption>
          </figure>
        ))}
        <figure>
          <CardFront skill={tree} proof="practising" className="mv-rv-big" />
          <figcaption>Large (open card art)</figcaption>
        </figure>
      </div>

      <h2>The five proof states, and locked, with the chip shown</h2>
      <div className="mv-rv-row">
        {STATES.map((p) => (
          <figure key={p}>
            <CardFront skill={tree} proof={p} force="hover" />
            <figcaption>{PROOF_WORD[p]}</figcaption>
          </figure>
        ))}
        <figure>
          <CardFront skill={locked} proof="new" force="hover" />
          <figcaption>Locked</figcaption>
        </figure>
      </div>

      <h2>Opened: the card's back, at the open card's size</h2>
      <div className="mv-rv-row">
        {[
          { s: skills('sde').find((x) => x.id === 'recursion')!, p: 'fading' as Proof },
          { s: tree, p: 'practising' as Proof },
          { s: skills('sde').find((x) => x.id === 'arrays')!, p: 'proven' as Proof },
          { s: skills('sde').find((x) => x.id === 'graphs')!, p: 'new' as Proof },
          { s: locked, p: 'new' as Proof }
        ].map(({ s, p }) => (
          <figure key={s.id}>
            <div className="mv-rv-open">
              <CardBack skill={s} proof={p} />
            </div>
            <figcaption>{s.price ? 'Locked' : PROOF_WORD[p]}</figcaption>
          </figure>
        ))}
      </div>

      <h2>The Proven reveal on the Board's end card</h2>
      <div className="mv-rv-end endcard">
        <ProvenReveal card="bst" title="Inserting into a search tree" line="Right on the first try, with no hints." />
      </div>

      {(['sde', 'pm'] as PersonaId[]).map((id) => (
        <section key={id}>
          <h2>Every card: {NAMES[id]}</h2>
          <table className="mv-rv-grid">
            <thead>
              <tr>
                <td />
                {STATES.map((p) => (
                  <th key={p} scope="col">{PROOF_WORD[p]}</th>
                ))}
                <th scope="col">Locked</th>
              </tr>
            </thead>
            <tbody>
              {skills(id).map((s) => (
                <tr key={s.id}>
                  <th scope="row">{s.t}</th>
                  {STATES.map((p) => (
                    <td key={p}>
                      <span className={`mv-rv-sw ${p}`}>
                        <ChalkArt id={s.id} art={s.art} proof={p} size={48} />
                      </span>
                    </td>
                  ))}
                  <td>
                    <span className="mv-rv-sw new">
                      <ChalkArt id={s.id} art={s.art} proof="new" locked size={48} />
                    </span>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </section>
      ))}
    </main>
  )
}
