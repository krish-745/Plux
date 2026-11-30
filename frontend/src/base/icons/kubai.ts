/** Concept → Kubai Icons (MIT, Kubai087 and contributors, github.com/kubai087/kubai-icons). Two-tone for objects, line for plain glyphs. Imported one by one so the bundle carries only these. */
import { createKubaiIcon, type KubaiIconComponent } from 'kubai-icons-react'
import { KUBAI_EXTRA } from './kubai-extra'
import DSunrise from 'kubai-icons-react/duotone/icons/sunrise'
import DRoute from 'kubai-icons-react/duotone/icons/route'
import DPresentation from 'kubai-icons-react/duotone/icons/presentation'
import DUserRound from 'kubai-icons-react/duotone/icons/user-round'
import DBookOpen from 'kubai-icons-react/duotone/icons/book-open'
import DStickyNote from 'kubai-icons-react/duotone/icons/sticky-note'
import DScanText from 'kubai-icons-react/duotone/icons/scan-text'
import DSparkles from 'kubai-icons-react/duotone/icons/sparkles'
import DMic from 'kubai-icons-react/duotone/icons/mic'
import DKeyboard from 'kubai-icons-react/duotone/icons/keyboard'
import DPause from 'kubai-icons-react/duotone/icons/pause'
import DPlay from 'kubai-icons-react/duotone/icons/play'
import DVolume from 'kubai-icons-react/duotone/icons/volume'
import DLock from 'kubai-icons-react/duotone/icons/lock'
import DClock from 'kubai-icons-react/duotone/icons/clock'
import DBell from 'kubai-icons-react/duotone/icons/bell'
import DTrash from 'kubai-icons-react/duotone/icons/trash'
import DUndo from 'kubai-icons-react/duotone/icons/undo'
import DFlag from 'kubai-icons-react/duotone/icons/flag'
import DList from 'kubai-icons-react/duotone/icons/list'
import DLogOut from 'kubai-icons-react/duotone/icons/log-out'
import DBus from 'kubai-icons-react/duotone/icons/bus'
import DPencil from 'kubai-icons-react/duotone/icons/pencil'
import DCamera from 'kubai-icons-react/duotone/icons/camera'
import DQuote from 'kubai-icons-react/duotone/icons/quote'
import LArrowUp from 'kubai-icons-react/line/icons/arrow-up'
import LArrowRight from 'kubai-icons-react/line/icons/arrow-right'
import LChevronRight from 'kubai-icons-react/line/icons/chevron-right'
import LArrowDown from 'kubai-icons-react/line/icons/arrow-down'
import LX from 'kubai-icons-react/line/icons/x'
import LCheck from 'kubai-icons-react/line/icons/check'
import LPlus from 'kubai-icons-react/line/icons/plus'

/* Built from repo data until the pin reaches 0.18 (kubai-extra.ts). */
const DFlame = createKubaiIcon('Flame', KUBAI_EXTRA.flame as never)
const DZap = createKubaiIcon('Zap', KUBAI_EXTRA.zap as never)
const DVolumeX = createKubaiIcon('VolumeX', KUBAI_EXTRA['volume-x'] as never)
const DPanelLeftClose = createKubaiIcon('PanelLeftClose', KUBAI_EXTRA['panel-left-close'] as never)

export const KUBAI: Record<string, KubaiIconComponent> = {
  home: DSunrise,
  map: DRoute,
  board: DPresentation,
  user: DUserRound,
  flame: DFlame,
  bolt: DZap,
  book: DBookOpen,
  notes: DStickyNote,
  snap: DScanText,
  spark: DSparkles,
  mic: DMic,
  keyboard: DKeyboard,
  pause: DPause,
  play: DPlay,
  sound: DVolume,
  mute: DVolumeX,
  lock: DLock,
  clock: DClock,
  bell: DBell,
  trash: DTrash,
  undo: DUndo,
  flag: DFlag,
  list: DList,
  panel: DPanelLeftClose,
  exit: DLogOut,
  bus: DBus,
  pen: DPencil,
  camera: DCamera,
  quotes: DQuote,
  send: LArrowUp,
  arrow: LArrowRight,
  chev: LChevronRight,
  chevron: LArrowDown,
  close: LX,
  check: LCheck,
  plus: LPlus,
}
