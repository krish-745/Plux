/**
 * /admin-test: the team's testing lab (stream 6). Not a student screen. It shows what the backend does at each step,
 * and compares a run with its saved reference. All work happens on the Professor server; this page only asks and shows.
 */
import { useEffect, useState } from 'react'
import { API, api } from './api'
import AskPanel from './AskPanel'
import ChatPanel from './ChatPanel'
import CallLog from './CallLog'
import GraphPanel from './GraphPanel'
import ModelPanel from './ModelPanel'
import PlanPanel from './PlanPanel'
import ResetPanel from './ResetPanel'
import s from './admin-test.module.css'

export default function AdminTest() {
  const [up, setUp] = useState<boolean | null>(null)
  const [version, setVersion] = useState(0)
  const [resets, setResets] = useState(0)
  const bump = () => setVersion((v) => v + 1)
  const afterReset = () => {
    bump()
    setResets((r) => r + 1)
  }

  useEffect(() => {
    api
      .health()
      .then(() => setUp(true))
      .catch(() => setUp(false))
  }, [])

  return (
    <div className={s.page}>
      <header className={s.top}>
        <div>
          <h1>Testing lab</h1>
          <p className={s.muted}>For the team only. See what each part of the backend does, and compare with a saved reference.</p>
        </div>
        <span className={up ? s.chipOk : up === false ? s.chipBad : s.chip} role="status">
          {up == null ? 'Checking server…' : up ? 'Server connected' : `Server not reachable at ${API}`}
        </span>
      </header>

      <main className={s.grid}>
        <ModelPanel onCalled={bump} />
        <div className={s.side}>
          <ResetPanel onReset={afterReset} />
        </div>
        <div className={s.full}>
          <ChatPanel key={resets} onCalled={bump} />
        </div>
        <div className={s.full}>
          <AskPanel onCalled={bump} />
        </div>
        <div className={s.full}>
          <PlanPanel key={resets} onCalled={bump} />
        </div>
        <div className={s.full}>
          {/* Remounts after a reset, which reloads the graph files. */}
          <GraphPanel key={resets} />
        </div>
        <div className={s.full}>
          <CallLog version={version} />
        </div>
      </main>
    </div>
  )
}
