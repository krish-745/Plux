/** Talk (Just talk, §3.5): opened from the dock, full screen. Filled in with VoiceRoom. */
import { agent } from './agent'

export default function TalkScreen() {
  return (
    <div className="ag-talkscreen" role="dialog" aria-label="Talk">
      <button type="button" className="pill small" onClick={() => (agent.talk = false)}>
        Back
      </button>
    </div>
  )
}
