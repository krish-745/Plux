/** Studio: Canvas (stub, being built). */
import { StudioBar } from '@/base/arena'
import type { GoalId } from '../data'

export default function CanvasRoom({ onLeave }: { goal: GoalId; onLeave: () => void }) {
  return <main className="ar1-room"><StudioBar icon="cells" word="Canvas" brief="Being built" onLeave={onLeave} /></main>
}
