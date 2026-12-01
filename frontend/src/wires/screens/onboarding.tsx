/* Round 3: Onboarding wireframes. Being rebuilt by a fork; see the round 3 brief. */
import { Ph, type Screen } from '../kit'

export const onboarding: Screen = {
  id: 'onboarding',
  label: 'Onboarding',
  tab: 'Today',
  variants: [{ name: 'Placeholder', axis: 'being built in round 3', render: () => <Ph label="Onboarding is being rebuilt" h={400} /> }],
}
