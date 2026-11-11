/** The professor at icon size, wearing the mood of whatever this row is about. */
import FundaAvatar from '@/funda/FundaAvatar'
import { MOODS, type Mood, type MoodId } from './moods'

export default function Face({ mood, size = 40, tone = 'Moon', className }: { mood: MoodId; size?: number; tone?: string; className?: string }) {
  const m: Mood = MOODS[mood]
  return <FundaAvatar className={['face', className].filter(Boolean).join(' ')} state={m.state} expression={m.expression ?? 'neutre'} size={size} tone={tone} />
}
