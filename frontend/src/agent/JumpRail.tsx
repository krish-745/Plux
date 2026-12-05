/**
 * The jump pill for a plain scroller (useFollowEnd): only when something landed out of view, at the scroller's foot,
 * saying what arrived. The chat layer's own pill and rail (chat.css), so both look the same.
 */
import Icon from '@/base/Icon'
import '@/base/chat/chat.css'

export function JumpRail({ show, words, onJump }: { show: boolean; words: string; onJump: () => void }) {
  return (
    <span className="cht-jump-rail">
      {show && (
        <button type="button" className="pill small cht-jump" onClick={onJump}>
          <span>{words}</span>
          <Icon name="arrow" size={12} className="cht-jump-ic" />
        </button>
      )}
    </span>
  )
}
