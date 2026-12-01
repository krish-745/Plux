/* Round 3: Admin wireframes. Being rebuilt by a fork; see the round 3 brief. */
import { Ph, type Screen } from '../kit'

export const admin: Screen = {
  id: 'admin',
  label: 'Admin',
  tab: 'You',
  variants: [{ name: 'Placeholder', axis: 'being built in round 3', render: () => <Ph label="Admin is being rebuilt" h={400} /> }],
}
