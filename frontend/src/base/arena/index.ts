// Arena kit v2: the match drawn in cells. The tape (you and the opponent on the goal's axes), the roster with a lean
// mark per row, the slide that starts the clock with its terms as marks, and the record as cells. The cards (opponent,
// pass, mini) stay for the one place a character stands in: the talk room. Inside a room: the clock, the question cells, the
// verdict, the tape's moving row, the rubric row, the hint deck and the run strip.
export { OpponentCard, YouCard, MiniCard } from './MatchCard'
export { Tape, hardest } from './Tape'
export { Rack, type RackGroup } from './Rack'
export { EnterKey, HouseRules, TermMarks } from './EnterKey'
export { Roster, LeanMark, type RosterGroup } from './Roster'
export { Ring, CLASH, type Bell } from './Ring'
export { Played, Record, type PlayedMatch, type PlayedState } from './Played'
export { COUNTS_WORD, type Axis, type Counts, type Opponent, type Tint } from './types'
export { Clock, Cells, FlagKey, Verdict, TapeMove, RubricRow, type CellState } from './Room'
export { HintStack, type Rung } from './Hints'
export { RunStrip, type Tick } from './Run'
export { StudioBar, StudioReport, CheckCells, Pin, type StudioCheck } from './Studio'
