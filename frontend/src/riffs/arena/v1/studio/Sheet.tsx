/** Studio: Sheet (stub, being built). */
import { StudioBar } from '@/base/arena'
import type { GoalId } from '../data'

export default function SheetRoom({ onLeave }: { goal: GoalId; onLeave: () => void }) {
  return <main className="ar1-room"><StudioBar icon="cells" word="Sheet" brief="Being built" onLeave={onLeave} /></main>
}
