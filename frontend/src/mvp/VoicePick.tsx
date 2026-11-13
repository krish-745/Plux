/** YOU-05: how the Professor sounds, changeable any time. The same choice onboarding asks for (ONB-09). */
import { cx } from '@/base/cx'
import { useTrack } from '@/base/store'
import { VOICES, prefs } from './prefs'

const SAMPLE = { Warm: 'Nearly. At 3 you turned left, but 7 is bigger. Try once more; you’ve got this.', Crisp: 'Wrong turn at 3. Bigger goes right. Again.', Strict: 'No. 7 is bigger than 3, so it goes right. Redo it without a hint.' }
/* Y5: the same voice when you get it right, so the choice shows both sides. */
const RIGHT = { Warm: 'Yes, and you checked 7 against 3 before moving. That habit is what makes trees easy.', Crisp: 'Right. Next one.', Strict: 'Correct. Now do the next one without drawing the tree.' }

export default function VoicePick() {
  useTrack(prefs)
  return (
    <section className="mv-voice" data-req="YOU-05" aria-labelledby="mv-voice-h">
      <h3 id="mv-voice-h" className="mv-sr">
        How I sound
      </h3>
      <div className="mv-voice-opts" role="radiogroup" aria-labelledby="mv-voice-h">
        {VOICES.map((v) => (
          <button key={v.id} role="radio" aria-checked={prefs.voice === v.id} className={cx('mv-voice-opt', { on: prefs.voice === v.id })} onClick={() => (prefs.voice = v.id)}>
            <b>{v.id}</b>
            <small>{v.line}</small>
          </button>
        ))}
      </div>
      <dl className="mv-voice-sample" aria-live="polite">
        <div>
          <dt>When you miss one</dt>
          <dd>“{SAMPLE[prefs.voice]}”</dd>
        </div>
        <div>
          <dt>When you get it right</dt>
          <dd>“{RIGHT[prefs.voice]}”</dd>
        </div>
      </dl>
    </section>
  )
}
