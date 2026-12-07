/** The professor at icon size, wearing the mood of whatever this row is about. */
import PluxAvatar from '@/plux/PluxAvatar'
import { MOODS, type Mood, type MoodId } from './moods'

export default function Face({ mood, size = 40, tone = 'Moon', className }: { mood: MoodId; size?: number; tone?: string; className?: string }) {
  const m: Mood = MOODS[mood]
  return <PluxAvatar className={['face', className].filter(Boolean).join(' ')} state={m.state} expression={m.expression ?? 'neutre'} size={size} tone={tone} />
}
