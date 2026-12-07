/** YOU-05: how the Professor sounds, changeable any time. The same choice onboarding asks for (ONB-09). */
import { Radio, RadioGroup } from '@ui-sdk/react/radio'
import { cx } from '@/base/cx'
import { useTrack } from '@/base/store'
import { VOICES, prefs } from './prefs'

const SAMPLE = { Warm: 'Nearly. At 3 you turned left, but 7 is bigger. Try once more; you’ve got this.', Crisp: 'Wrong turn at 3. Bigger goes right. Again.', Strict: 'No. 7 is bigger than 3, so it goes right. Redo it without a hint.' }

export default function VoicePick() {
  useTrack(prefs)
  return (
    <section className="mv-voice" data-req="YOU-05" aria-labelledby="mv-voice-h">
      <h3 id="mv-voice-h">How I sound</h3>
      <RadioGroup className="mv-voice-opts" aria-labelledby="mv-voice-h" value={prefs.voice} onValueChange={(v) => v && (prefs.voice = v as typeof prefs.voice)}>
        {VOICES.map((v) => (
          <Radio key={v.id} value={v.id} className={cx('mv-voice-opt', { on: prefs.voice === v.id })}>
            <b>{v.id}</b>
            <small>{v.line}</small>
          </Radio>
        ))}
      </RadioGroup>
      <p className="mv-voice-sample">
        <small>When you miss one:</small> “{SAMPLE[prefs.voice]}”
      </p>
    </section>
  )
}
