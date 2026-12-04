/** Studio: Pad (stub, being built). */
import { StudioBar } from '@/base/arena'
import type { GoalId } from '../data'

export default function PadRoom({ onLeave }: { goal: GoalId; onLeave: () => void }) {
  return <main className="ar1-room"><StudioBar icon="cells" word="Pad" brief="Being built" onLeave={onLeave} /></main>
}
