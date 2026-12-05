/**
 * "Plux asks", from the student's own onboarding claim: GET /api/students/{sid}/pass gives teach.topic, the thing they
 * said they can teach. The short check is the per-topic one (GET .../topics/{topic}/check, graded by POST .../check/answers).
 * No claim, no card. A check writes no evidence on the server, so the result here is only said, never marked Proven.
 */
import { useEffect, useState } from 'react'
import { liveOr, get, sid } from '@/api/client'
import { underTest } from '../api-more'
import { gradeTopicCheck, topicCheck, type ApiCheckQ } from '../api'

type Phase = { s: 'ask' } | { s: 'asking'; qs: ApiCheckQ[]; picked: (number | null)[] } | { s: 'done'; right: number; of: number } | { s: 'later' } | { s: 'error' }

export default function LiveClaim() {
  const [topic, setTopic] = useState<string | null>(null)
  const [p, setP] = useState<Phase>({ s: 'ask' })
  useEffect(() => {
    if (underTest()) return
    let gone = false
    void liveOr(() => get<{ teach: { code: string; topic: string } | null }>(`/api/students/${encodeURIComponent(sid())}/pass`), null, 'you: claim').then((r) => {
      if (!gone && r.live && r.data?.teach?.topic) setTopic(r.data.teach.topic)
    })
    return () => { gone = true }
  }, [])
  if (!topic) return null
  const start = async () => {
    try {
      const c = await topicCheck(topic)
      setP(c.questions.length ? { s: 'asking', qs: c.questions, picked: c.questions.map(() => null) } : { s: 'error' })
    } catch { setP({ s: 'error' }) }
  }
  const pick = async (k: number, n: number) => {
    if (p.s !== 'asking' || p.picked[k] != null) return
    const picked = p.picked.map((x, i) => (i === k ? n : x))
    if (picked.some((x) => x == null)) { setP({ ...p, picked }); return }
    setP({ ...p, picked })
    try {
      const r = await gradeTopicCheck(topic, p.qs.map((q, i) => ({ item_id: q.item_id, response: picked[i]! })))
      setP({ s: 'done', right: r.right, of: r.of })
    } catch { setP({ s: 'error' }) }
  }
  if (p.s === 'later') return <p className="yr-claim-later yr-faint">{topic} waits. Plux asks again later.</p>
  if (p.s === 'done') return <p className="yr-claim-later">{topic}: {p.right} of {p.of} right. <span className="yr-faint">This check is practice; it doesn’t mark the skill Proven.</span></p>
  if (p.s === 'error') return <p className="yr-claim-later yr-faint">There’s no check for {topic} yet.</p>
  return (
    <div className="yr-claim">
      <div className="yr-claim-t">
        <span className="yo-advice-who">Plux asks</span>
        <b>You said you can teach {topic}. A short check shows where you stand.</b>
      </div>
      {p.s === 'asking' ? (
        <ol className="yr-claim-qs">
          {p.qs.map((q, k) => (
            <li key={q.item_id}>
              <span>{q.stem ?? q.text}</span>
              <span className="yr-claim-a">
                {(q.options ?? []).map((a, n) => (
                  <button key={a} type="button" className={`pill small ghosted yr-opt${p.picked[k] === n ? ' picked' : ''}`} disabled={p.picked[k] != null} onClick={() => void pick(k, n)}>{a}</button>
                ))}
              </span>
            </li>
          ))}
        </ol>
      ) : (
        <div className="yr-claim-acts">
          <button type="button" className="pill small matte accent" onClick={() => void start()}>Check it</button>
          <button type="button" className="yr-link" onClick={() => setP({ s: 'later' })}>Later</button>
        </div>
      )}
    </div>
  )
}
