'use client'
/**
 * Studio › Design system › Arena & Notebook: the parts the two new places will be built from, every state side by side,
 * plus two experiments (how the timer reads under pressure, how a diff shows). The pages themselves aren't built.
 * Parts: src/base/ds/. Inventory and recommendations: ops/tmp-arena-notebook-inventory.md.
 */
import { useEffect, useState, type ReactNode } from 'react'
import { SegmentedControl, SegmentedControlIndicator, SegmentedControlItem } from '@ui-sdk/react/segmented-control'
import { Slider, SliderControl, SliderIndicator, SliderThumb, SliderTrack } from '@ui-sdk/react/slider'
import { Character, MockFlag, PastResults, SaveMistake, RubricReport, ScenarioCard, TalkControl, Timer, Transcript, TurnCount, clock, type Criterion, type Role, type TalkState, type TimerStyle } from '@/base/ds/Arena'
import { BlockView, CheatSheet, Cite, CiteCard, Claim, DiffProposal, DraftNotes, NotebookContents, NotebookEmpty, NotebookLog, NotebookPage, TreeScene, VersionHistory, type DiffView, type Piece, type Section, type Source } from '@/base/ds/Notebook'
import { Shelf, type ShelfBook } from '@/base/ds/Shelf'
import { FailedSave, ModelDown, Offline, StepLoader } from '@/base/ds/States'
import { usePageHidden } from '@/base/ds/glyphs'
import './an-lab.css'

/* ---------- Sample data (no real people) ---------- */

const TECH: Role = { glyph: 'T', kind: 'interviewer', title: 'Technical round', who: 'Backend interviewer, mid-size product company' }
const INVESTOR: Role = { glyph: '₹', kind: 'investor', title: 'Seed pitch', who: 'An angel who has heard 40 pitches this month' }
const PROF: Role = { glyph: 'P', kind: 'prof', title: 'Meet a professor', who: 'Runs a systems lab; you want a summer project' }

const CRIT_DONE: Criterion[] = [
  { name: 'Problem solving', grades: [3, 3, 4], quote: 'I’d keep a token bucket per user, refilled every second, in Redis.', why: 'Picked a real design and sized it.' },
  { name: 'Trade-offs', grades: [2, 2, 2], quote: 'Sliding window is better, I think.', why: 'Named one option, didn’t say what it costs.' },
  { name: 'Clarity', grades: [3, 3, 3], quote: 'First the limit, then where it lives, then what happens on a burst.', why: 'Said the plan before the detail.' },
  { name: 'Edge cases', grades: [1, 3, 4], quote: 'If Redis is down we just… let them through?', why: 'The three gradings disagree on this one.' }
]
const CRIT_PENDING: Criterion[] = CRIT_DONE.map((c, i) => ({ ...c, grades: c.grades.map((g, j) => (i === 0 || j < (i === 1 ? 2 : 1) ? g : null)) }))

const TURNS = [
  { who: 'them' as const, text: 'Design a rate limiter for our public API. Go.', at: '0:04' },
  { who: 'you' as const, text: 'Okay so first, is the limit per user or per key?', at: '0:11' },
  { who: 'them' as const, text: 'Per key. A key can be shared across a team, and', at: '0:16', cut: true },
  { who: 'you' as const, text: 'Then a token bucket per key, refilled every', at: '0:19', partial: true }
]
const TURNS_TEXT = [
  { who: 'them' as const, text: 'Achha, one moment.', at: '0:52', reflex: true },
  { who: 'them' as const, text: 'What happens to a burst of 500 requests in one second?', at: '0:53' }
]

const L14: Source = { id: 'cn-ds-14', label: 'Lec 14', title: 'Class notes · Lecture 14, AVL trees', line: 'After an insert, walk up from the new node; the first node whose balance is ±2 is where you rotate.' }
const L15: Source = { id: 'cn-ds-15', label: 'Lec 15', title: 'Class notes · Lecture 15, heaps', line: 'Building a heap bottom-up costs O(n): most nodes sit near the leaves and barely move.' }

const SECTIONS: Section[] = [
  {
    skill: 'AVL rotations',
    mastery: 'practised',
    blocks: [
      {
        kind: 'text',
        by: 'plux',
        text: (
          <>
            <Claim src={L14} lit>
              Rotate at the first node, walking up, whose balance is ±2.
            </Claim>{' '}
            You got this wrong twice.
          </>
        ),
        from: 'Plux’s summary · from your saves'
      },
      { kind: 'scene', title: 'Search tree', from: 'Saved from the Board · Lesson 3' },
      { kind: 'question', q: 'Insert 4 into this AVL tree. Which rotation?', yours: 'Left', right: 'Right at 8', from: 'Daily deck · Tuesday' }
    ]
  },
  {
    skill: 'Heaps',
    mastery: 'proven',
    blocks: [
      { kind: 'citation', line: L15.line, from: 'Saved word for word · Lecture 15' },
      { kind: 'own', text: 'heapify goes bottom-up. like settling sand', from: 'You · in the dock' }
    ]
  }
]
const LOOSE = [{ kind: 'own' as const, text: 'ask about tries in the tutorial', from: 'You · Monday' }]

const PIECES: Piece[] = [
  { t: 'An AVL tree rebalances with rotations. ' },
  { t: 'Rotations are kind of tricky and there are four of them which is a lot to remember. ', op: 'cut' },
  { t: 'Walk up from the new node; ', op: 'add' },
  { t: 'at the first node whose balance is ±2, rotate' },
  { t: ' toward the short side', op: 'add' },
  { t: '. ' },
  { t: 'Also I think heaps are similar? ', op: 'cut' }
]

const VERSIONS = [
  { n: 7, what: 'Merged two tree notes', who: 'plux' as const, when: 'just now' },
  { n: 6, what: 'Added “heapify goes bottom-up”', who: 'you' as const, when: 'Mon 21:40' },
  { n: 5, what: 'Summary at the top of Trees', who: 'plux' as const, when: 'Mon 18:02' },
  { n: 4, what: 'Saved the AVL question', who: 'you' as const, when: 'Sun 11:15' }
]

const GRADE_STEPS = [
  { label: 'Reading your answers', secs: 2 },
  { label: 'Grading 1 of 3', secs: 3 },
  { label: 'Grading 2 of 3', secs: 3 },
  { label: 'Grading 3 of 3', secs: 3 },
  { label: 'Checking they agree', secs: 1 }
]

/* ---------- Lab furniture ---------- */

function Spec({ label, note, children, wide }: { label: string; note?: string; children: ReactNode; wide?: boolean }) {
  return (
    <figure className={wide ? 'anl-spec is-wide' : 'anl-spec'}>
      <div className="anl-stage">{children}</div>
      <figcaption>
        <b>{label}</b>
        {note && <span>{note}</span>}
      </figcaption>
    </figure>
  )
}

function Block({ title, note, children, cls }: { title: string; note?: string; children: ReactNode; cls?: string }) {
  return (
    <section className="ds-sec anl-sec">
      <h2>{title}</h2>
      {note && <p className="st-note">{note}</p>}
      <div className={cls ? `anl-grid ${cls}` : 'anl-grid'}>{children}</div>
    </section>
  )
}

/* ---------- Experiments ---------- */

function TimerExperiment() {
  const [left, setLeft] = useState(42)
  const [run, setRun] = useState(false)
  useEffect(() => {
    if (!run) return
    const t = setInterval(() => setLeft((l) => (l <= 0 ? 0 : l - 1)), 1000)
    return () => clearInterval(t)
  }, [run])
  useEffect(() => {
    if (left <= 0) setRun(false)
  }, [left])
  const looks: TimerStyle[] = ['digits', 'ring', 'bar']
  return (
    <section className="ds-sec anl-sec">
      <h2>Experiment: the timer under pressure</h2>
      <p className="st-note">Three readings of one clock. Drag to the last minute and the last ten seconds, or run it live. Each zone change carries a word and a colour; nothing pulses.</p>
      <div className="anl-controls">
        <Slider className="ui-slider anl-scrub" value={left} min={0} max={180} step={1} onValueChange={(v) => setLeft(v as number)}>
          <span className="ui-slider-label">Time left</span>
          <span className="ui-slider-value">{clock(left)}</span>
          <SliderControl className="ui-slider-control">
            <SliderTrack className="ui-slider-track">
              <SliderIndicator className="ui-slider-ind" />
              <SliderThumb className="ui-slider-thumb" aria-label="Time left" />
            </SliderTrack>
          </SliderControl>
        </Slider>
        <button type="button" className="pill small" onClick={() => setRun((r) => !r)}>
          {run ? 'Pause' : 'Run live'}
        </button>
        <button type="button" className="pill small ghosted" onClick={() => (setLeft(15), setRun(true))}>
          Last 15 s
        </button>
      </div>
      <div className="anl-grid is-3">
        {looks.map((l) => (
          <Spec key={l} label={l === 'digits' ? 'A · Digits in a well' : l === 'ring' ? 'B · Ring that drains' : 'C · Thin bar'}>
            <Timer left={left} total={180} look={l} />
          </Spec>
        ))}
      </div>
      <h3 className="anl-sub">Every zone, each reading</h3>
      <div className="anl-zones">
        {looks.map((l) => (
          <div key={l} className="anl-zone-row">
            {[
              [600, 'Calm'],
              [48, 'Last minute'],
              [7, 'Last 10 s'],
              [312, 'Paused'],
              [0, 'Over']
            ].map(([s, name]) => (
              <Spec key={name} label={name as string}>
                <Timer left={s as number} total={900} look={l} paused={name === 'Paused'} />
              </Spec>
            ))}
          </div>
        ))}
      </div>
      <div className="anl-row">
        <Spec label="Role-play turn cap" note="12 turns or 15 minutes, whichever first (R-255)">
          <TurnCount used={9} />
        </Spec>
      </div>
    </section>
  )
}

function DiffExperiment() {
  const [view, setView] = useState<DiffView>('margin')
  const [state, setState] = useState<'proposed' | 'accepted' | 'declined' | 'editing'>('proposed')
  return (
    <section className="ds-sec anl-sec">
      <h2>Experiment: Plux’s edit as a diff</h2>
      <p className="st-note">Inline marks, side by side, or cuts parked in the margin until you put them back. Switch, then try Accept, Edit and Decline.</p>
      <div className="anl-controls">
        <SegmentedControl className="ui-seg" aria-label="Diff view" value={view} onValueChange={(v) => (setView(v as DiffView), setState('proposed'))}>
          <SegmentedControlIndicator className="ui-seg-ind" />
          {(['inline', 'split', 'margin'] as DiffView[]).map((v) => (
            <SegmentedControlItem key={v} value={v} className="ui-seg-item">
              {v === 'inline' ? 'Inline' : v === 'split' ? 'Side by side' : 'Margin'}
            </SegmentedControlItem>
          ))}
        </SegmentedControl>
      </div>
      <div className="anl-live">
        <DiffProposal
          title="Tighten your AVL note"
          pieces={PIECES}
          view={view}
          state={state}
          onAccept={() => setState('accepted')}
          onDecline={() => setState('declined')}
          onEdit={() => setState('editing')}
          onCancel={() => setState('proposed')}
          onUndo={() => setState('proposed')}
        />
      </div>
      <h3 className="anl-sub">All three, as proposed</h3>
      <div className="anl-grid is-diff">
        {(['inline', 'split', 'margin'] as DiffView[]).map((v) => (
          <Spec key={v} label={v === 'inline' ? 'A · Inline' : v === 'split' ? 'B · Side by side' : 'C · Margin'}>
            <DiffProposal title="Tighten your AVL note" pieces={PIECES} view={v} />
          </Spec>
        ))}
      </div>
      <h3 className="anl-sub">States</h3>
      <div className="anl-grid is-2">
        <Spec label="Touches your own words" note="Marked; needs a yes (NB-05)">
          <DiffProposal title="Merge your two heap notes" pieces={[{ t: 'heapify goes bottom-up' }, { t: ', in O(n)', op: 'add' }, { t: '. like settling sand', op: 'cut' }]} ownBlock />
        </Spec>
        <Spec label="Editing" note="Your version replaces Plux’s">
          <DiffProposal title="Tighten your AVL note" pieces={PIECES} state="editing" />
        </Spec>
        <Spec label="Accepted" note="Folds to one line, with Undo">
          <DiffProposal title="" pieces={PIECES} state="accepted" />
        </Spec>
        <Spec label="Declined" note="Nothing changed">
          <DiffProposal title="" pieces={PIECES} state="declined" />
        </Spec>
      </div>
    </section>
  )
}

/* ---------- The section ---------- */

export default function ArenaNotebookLab() {
  const hidden = usePageHidden()
  const [flag, setFlag] = useState(false)
  const [saved, setSaved] = useState(false)
  const [talk, setTalk] = useState<TalkState>('idle')
  const talks: [TalkState, 'push' | 'free', string][] = [
    ['idle', 'push', 'Push to talk · idle'],
    ['listening', 'push', 'Held · listening'],
    ['thinking', 'free', 'Plux thinking'],
    ['speaking', 'free', 'Hands-free · speaking'],
    ['interrupted', 'free', 'Interrupted'],
    ['failed', 'push', 'Mic off · text takes over']
  ]
  return (
    <div className="anl" data-hidden={hidden || undefined}>
      <header className="anl-head">
        <h2>Arena &amp; Notebook</h2>
        <p className="st-note">The parts the two new places will be built from, every state side by side. The pages come later. Source and choices: ops/tmp-arena-notebook-inventory.md.</p>
      </header>

      <Block title="Arena · Scenario card" note="What’s offered for this goal (MOD-11), with the one Start. Evidence is always marked as capped.">
        <Spec label="Offered">
          <ScenarioCard role={TECH} brief="Five questions on backend design. It asks follow-ups and won’t help you." chips={['5 questions', '15 min']} />
        </Spec>
        <Spec label="Text only" note="No mic, or a judge without one">
          <ScenarioCard role={PROF} brief="Ask for a summer project. It wants to know what you’ve built." chips={['12 turns', '15 min']} state="text-only" />
        </Spec>
        <Spec label="Not offered by default" note="Quiet; you can still ask (MOD-12)">
          <ScenarioCard role={INVESTOR} brief="Two minutes to pitch, then questions on the numbers." chips={['12 turns', '10 min']} state="not-offered" />
        </Spec>
      </Block>

      <Block title="Arena · Plux in character" note="Plux steps out of itself first, plays the part, then comes back for the report (03b).">
        <Spec label="Steps out">
          <Character state="step-out" role={TECH} />
        </Spec>
        <Spec label="In character" note="Quiet badge; coaching is off">
          <Character state="in" role={TECH} />
        </Spec>
        <Spec label="Back">
          <Character state="back" role={TECH} />
        </Spec>
      </Block>

      <Block title="Arena · Talk control" note="Push to talk by default, hands-free with cut-in in interviews (VOX-03). The level loops only while someone talks, and holds still when the tab is hidden or motion is reduced.">
        {talks.map(([s, m, label]) => (
          <Spec key={label} label={label}>
            <TalkControl state={s} mode={m} />
          </Spec>
        ))}
        <Spec label="Live" note="Press and hold the key">
          <TalkControl state={talk} mode="push" onPress={(down) => setTalk(down ? 'listening' : 'thinking')} />
          <button type="button" className="pill small ghosted" onClick={() => setTalk('idle')}>
            Reset
          </button>
        </Spec>
      </Block>

      <Block title="Arena · Live transcript" note="A document, not bubbles. A cut-in keeps only what was heard; a reflex line is fainter, because it says nothing true or false.">
        <Spec label="Voice, mid-answer" wide>
          <Transcript turns={TURNS} />
        </Spec>
        <Spec label="Reflex line, then the question">
          <Transcript turns={TURNS_TEXT} />
        </Spec>
      </Block>

      <Block title="Arena · Rubric report" note="A score per criterion, your own words quoted, graded 3 times. Split gradings show and don’t count. Practice, capped, never proof alone (M5).">
        <Spec label="Graded" wide>
          <RubricReport title="Technical round · rate limiter" criteria={CRIT_DONE} />
        </Spec>
        <Spec label="Grading in progress" note="The one action waits until all three gradings land" wide>
          <RubricReport title="Technical round · rate limiter" criteria={CRIT_PENDING} />
        </Spec>
      </Block>

      <Block title="Arena · Save after a mock" note="Nothing saves during a timed mock; the results screen offers Save on flagged and wrong answers (NB-04, R-181).">
        <Spec label="Wrong answer, not saved">
          <SaveMistake q="Q7 · Which traversal of a BST gives sorted order? You said pre-order." saved={false} onSave={() => setSaved(true)} />
        </Spec>
        <Spec label="Saved">
          <SaveMistake q="Q7 · Which traversal of a BST gives sorted order? You said pre-order." saved />
        </Spec>
        <Spec label="Live">
          <SaveMistake q="Q11 · Flagged: the heap build question." saved={saved} onSave={() => setSaved(true)} />
        </Spec>
      </Block>

      <Block title="Arena · Past results" note="Each result is a ticket you open. Grading and split results stay quiet.">
        <Spec label="With results" wide>
          <PastResults
            results={[
              { title: 'Technical round · rate limiter', when: 'Today', state: 'done', agreed: '3 of 4 agreed', level: 3 },
              { title: 'Seed pitch', when: 'Today', state: 'grading' },
              { title: 'Meet a professor', when: 'Sat', state: 'split' }
            ]}
          />
        </Spec>
        <Spec label="None yet">
          <PastResults results={[]} />
        </Spec>
        <Spec label="Mock flag" note="During a timed mock: flag, no Save (NB-04)">
          <div className="anl-row">
            <MockFlag flagged={false} />
            <MockFlag flagged />
            <MockFlag flagged={flag} onToggle={() => setFlag((f) => !f)} />
          </div>
        </Spec>
      </Block>

      <TimerExperiment />

      <Block cls="is-page" title="Notebook · The page and its blocks" note="Sorted by code under course, unit and skill (NB-03). Each block shows who wrote it. The mastery dot comes from the engine, never from notes (NB-06).">
        <Spec label="Course notebook">
          <NotebookPage course="Data Structures" unit="Unit 3 · Trees" sections={SECTIONS} loose={LOOSE} />
        </Spec>
        <Spec label="Version history" note="Restore any version; Plux’s changes are marked">
          <VersionHistory versions={VERSIONS} picked={6} />
        </Spec>
      </Block>

      <Block title="Notebook · Citations" note="Every sentence Plux writes cites a class note (NB-09). The chip lights the sentence it supports.">
        <Spec label="Inline chip">
          <p className="anl-prose">
            <Claim src={L15}>A heap builds in O(n).</Claim>
          </p>
        </Spec>
        <Spec label="Open">
          <CiteCard src={L14} standalone />
        </Spec>
        <Spec label="No class notes" note="Says so instead of filling in (R-186)">
          <p className="anl-prose">
            Tries: <Cite src={null} />
          </p>
        </Spec>
      </Block>

      <DiffExperiment />

      <ShelfLab />

      <Block title="Notebook · The log, contents and Make me notes" note="The log keeps everything, newest first by day; a mistake reads at full strength. Contents sit under the shelf while a book is open. Make me notes is one proposal: weak skills first, every line cited, nothing added till you accept (NB-09).">
        <Spec label="The log" wide>
          <NotebookLog onOpen={() => {}} items={LOG} />
        </Spec>
        <Spec label="Contents">
          <NotebookContents current="BST delete" onJump={() => {}} items={[{ id: 'a', skill: 'BST insert', m: 'practised', n: 2 }, { id: 'BST delete', skill: 'BST delete', m: 'shaky', n: 3 }, { id: 'c', skill: 'Heaps', m: 'proven', n: 1 }, { id: 'd', skill: 'Hashing', m: 'new', n: 0 }, { id: 'e', skill: 'Loose', n: 1 }]} />
        </Spec>
        <Spec label="Make me notes" wide>
          <DraftNotes title="Notes for Data Structures" parts={[{ skill: 'AVL rotations', m: 'shaky', saved: 1, lines: [{ text: 'After an insert, walk up from the new node; rotate at the first one whose balance is ±2.', src: L14 }] }, { skill: 'Hashing', m: 'new', saved: 0, lines: [] }]} />
        </Spec>
      </Block>

      <Block title="Notebook · Live blocks" note="A saved mistake keeps its answer hidden till you pick (think before reveal). A saved scene draws again from its own id and asks its own check. Both are practice and never count as proof (NB-06).">
        <Spec label="Try it again">
          <ul className="an-blocks"><BlockView b={{ kind: 'question', q: 'Delete 8 from this tree. What takes its place?', yours: '7', right: '9, the in-order successor', options: ['7', '9', '10'], answer: 1, due: 'Tomorrow’s deck', from: 'CS 201 mock · Q4' }} /></ul>
        </Spec>
        <Spec label="Draw it again">
          <ul className="an-blocks"><BlockView b={{ kind: 'scene', title: 'Search tree, 8 at the root', from: 'Board · lesson 1', art: () => <TreeScene />, check: { q: 'Insert 6. Where does it land?', options: ['Left of 7', 'Right of 3'], right: 0 } }} /></ul>
        </Spec>
      </Block>

      <Block title="Notebook · Cheat sheet and empty states" note="The cheat sheet is the one paper object in the Notebook (NB-08).">
        <Spec label="Cheat sheet" wide>
          <CheatSheet course="Data Structures" exam="End-sem" />
        </Spec>
        <Spec label="Empty">
          <NotebookEmpty />
        </Spec>
        <Spec label="Closed during a check" note="NB-06, R-185">
          <NotebookEmpty state="closed" />
        </Spec>
      </Block>

      <Block title="Shared · Loading, offline, failed, model down" note="Every wait names its step. Every failure keeps the work and offers one way on (G5).">
        <Spec label="Working, names its step">
          <StepLoader steps={GRADE_STEPS} at={2} />
        </Spec>
        <Spec label="Slow" note="After 600 ms">
          <StepLoader steps={GRADE_STEPS} at={3} state="slow" open={false} />
        </Spec>
        <Spec label="Done" note="Folds to a summary">
          <StepLoader steps={GRADE_STEPS} at={5} state="done" />
        </Spec>
        <Spec label="Offline">
          <Offline />
        </Spec>
        <Spec label="Failed save">
          <FailedSave />
        </Spec>
        <Spec label="Model down" note="Code answers, and says so">
          <ModelDown reply="Next up is AVL rotations, 12 minutes. Your mid-sem is in 19 days." />
        </Spec>
      </Block>
    </div>
  )
}

/* ---------- The shelf (Notebook's Shelf + Library, the lead's drawing, 4 Dec) ---------- */

const SHELF: ShelfBook[] = [
  { id: 'ds', title: 'Data Structures', code: 'CS 201', kind: 'course', coming: 1, peek: { lines: [{ skill: 'BST delete', text: 'Two children: swap with the in-order successor.' }, { skill: 'Heaps', text: 'Building a heap bottom-up costs O(n).' }], dots: ['practised', 'shaky', 'proven'], count: '8 kept' } },
  { id: 'os', title: 'Operating Systems', code: 'CS 202', kind: 'course', fresh: 2, peek: { lines: [{ skill: 'Scheduling', text: 'Round robin: a fixed slice, then the back of the queue.' }], dots: ['shaky'], count: '3 kept' } },
  { id: 'db', title: 'Databases', code: 'CS 204', kind: 'course', peek: { lines: [], dots: [], count: '' } },
  { id: 'goal', title: 'Backend engineer', code: 'Goal', kind: 'goal', peek: { lines: [{ skill: 'Rate limiting', text: 'token bucket per key, refill every second' }], dots: ['practised'], count: '2 kept' } },
  { id: 'mix', title: 'DS and OS', code: 'Mix', kind: 'mix', peek: { lines: [], dots: [], count: '11 kept' } },
]

const LOG = [
  { id: '1', kind: 'Mistake', text: 'Delete 8 from this tree. What takes its place?', where: 'BST delete · Data Structures', day: 'Today', loud: true },
  { id: '2', kind: 'Line', text: 'Round robin: each process gets a fixed slice.', where: 'Scheduling · Operating Systems', day: 'Today', fresh: true, dim: true },
  { id: '3', kind: 'Your words', text: 'heapify goes bottom-up. like settling sand', where: 'Heaps · Data Structures', day: 'Last week' },
]

function ShelfLab() {
  const [open, setOpen] = useState<string | null>('ds')
  return (
    <Block title="Notebook · The shelf" note="Books stand spine out. Hover or focus one and it slides forward and turns its cover to you; leave and it turns back; click opens it. The open book stays half pulled. A diamond: a saved mistake comes back soon. Transform only, no GPU.">
      <Spec label="Shelf" wide>
        <Shelf books={SHELF} open={open} onOpen={(id) => setOpen(id === open ? null : id)} add={{ label: 'New mix', onClick: () => {} }} />
      </Spec>
    </Block>
  )
}
