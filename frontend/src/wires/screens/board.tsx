/* Round 3: Board wireframes. Being rebuilt by a fork; see the round 3 brief. */
import { Ph, type Screen } from '../kit'

export const board: Screen = {
  id: 'board',
  label: 'Board',
  tab: 'Board',
  variants: [{ name: 'Placeholder', axis: 'being built in round 3', render: () => <Ph label="Board is being rebuilt" h={400} /> }],
}
