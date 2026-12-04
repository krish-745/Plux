/**
 * Stock scenes: what the pipeline would have generated and verified earlier, kept so a student is never left with an
 * error (BRD-14). One per deep card we cover (SCP-13). They go through the same validator as a live scene; a test
 * fails if any of them stops passing.
 */
import type { Scene } from './types'

const s = (scene: Omit<Scene, 'v'>): Scene => ({ v: 1, ...scene })

export const STOCK: Scene[] = [
  s({
    card: 'bst', kind: 'tree', title: 'Where does a new key go?',
    data: { keys: [8, 3, 10, 1, 6], insert: 7 },
    beats: [
      { say: 'Backend interviews ask this in round one, and it’s the one you missed twice yesterday.' },
      { say: 'Five keys, added one at a time. Each one finds its spot by comparing on the way down.', draw: ['n8', 'e3', 'n3', 'e10', 'n10', 'e1', 'n1', 'e6', 'n6'] },
      { say: 'The whole rule: smaller goes <f ref="n3">left</f>, bigger goes <f ref="n10">right</f>. At every node, not just the top.', mark: ['n8'] },
      { say: 'Now 7 arrives. Where does it land?', ask: { q: 'place', prompt: 'Tap where 7 goes.', claimed: 's6R' } }
    ],
    rule: 'Smaller goes *left*. Bigger goes *right*.',
    variant: { data: { keys: [20, 12, 30, 25, 40], insert: 27 }, title: 'Where does 27 go?', ask: { q: 'place', prompt: 'Tap where 27 goes.' }, say: 'A new tree, no help this time.' },
    sayBack: { prompt: 'In one line: how do you find where a new key goes?', checklist: [
      { id: 'cmp', label: 'Compares at each node', any: ['compare', 'each node', 'every node', 'at each', 'check'] },
      { id: 'dir', label: 'Smaller left, bigger right', any: ['smaller', 'less', 'left'] },
      { id: 'stop', label: 'Stops at an empty spot', any: ['empty', 'null', 'free', 'leaf', 'no child'] }
    ] }
  }),
  s({
    card: 'metrics', kind: 'funnel', title: 'Where is the leak?',
    data: { stages: [{ label: 'Visited', n: 2000 }, { label: 'Signed up', n: 800 }, { label: 'Tried it', n: 520 }, { label: 'Came back', n: 130 }] },
    beats: [
      { say: 'You keep reaching for signups. Founders who fix the wrong step burn a month, so let’s find the right one.' },
      { say: 'Here’s a week of a study app. Each bar is how many people reached that step.', draw: ['b0', 'b1', 'b2', 'b3'] },
      { say: 'The rule: compare the share each step keeps, not the raw drop. <f ref="b0">Big numbers</f> shrink the most just by being big.' },
      { say: 'Which step leaks worst?', ask: { q: 'leak', prompt: 'Tap the step that loses the biggest share.', claimed: 't2' } }
    ],
    rule: 'Fix the step with the *smallest share* first.',
    variant: { data: { stages: [{ label: 'Saw the ad', n: 5000 }, { label: 'Opened', n: 900 }, { label: 'Paid', n: 600 }] }, title: 'Which step leaks worst?', ask: { q: 'leak', prompt: 'Tap the step that leaks worst.' }, say: 'A different product. On your own this time.' },
    sayBack: { prompt: 'In one line: how do you find the step to fix first?', checklist: [
      { id: 'share', label: 'Compares shares or rates', any: ['share', 'rate', 'percent', '%', 'ratio', 'proportion'] },
      { id: 'step', label: 'Step by step', any: ['each step', 'every step', 'step', 'stage'] },
      { id: 'small', label: 'Picks the smallest', any: ['smallest', 'lowest', 'worst', 'least', 'biggest drop'] }
    ] }
  }),
  s({
    card: 'recursion', kind: 'stack', title: 'What does factorial(4) return?',
    data: { fn: 'factorial', args: [4] },
    beats: [
      { say: 'Recursion is fading for you, and the base case is where it goes wrong. Ten minutes fixes it.' },
      { say: 'Each call waits on the one below it. Here’s the stack, top to bottom.', draw: ['f0', 'f1', 'f2', 'f3'] },
      { say: 'The rule: go down until the <f ref="f3">base case</f> answers, then multiply your way <f ref="f0">back up</f>.', mark: ['f3'] },
      { say: 'So what does the top call return?', ask: { q: 'value', prompt: 'What does factorial(4) return?', claimed: 'v:24' } }
    ],
    rule: 'Down to the *base case*, then back *up*.',
    variant: { data: { fn: 'sum', args: [5] }, ask: { q: 'value', prompt: 'What does sum(5) return?' }, say: 'A different function. No help: what does sum(5) return?' },
    sayBack: { prompt: 'In one line: how does a recursive call get its answer?', checklist: [
      { id: 'base', label: 'Names the base case', any: ['base case', 'base', 'stops'] },
      { id: 'down', label: 'Calls itself on a smaller input', any: ['smaller', 'itself', 'calls', 'n-1', 'n 1'] },
      { id: 'up', label: 'Combines on the way back', any: ['back up', 'returns', 'multiply', 'combine', 'unwind'] }
    ] }
  }),
  s({
    card: 'sched', kind: 'schedule', title: 'Shortest job first',
    data: { procs: [{ id: 'P1', arrive: 0, burst: 7 }, { id: 'P2', arrive: 1, burst: 3 }, { id: 'P3', arrive: 2, burst: 1 }, { id: 'P4', arrive: 3, burst: 4 }], policy: 'sjf' },
    beats: [
      { say: 'The OS mid-sem is in 19 days and Scheduling is at 3 of 5. This one always comes up.' },
      { say: 'Four processes. When each arrives, and how long it runs.', draw: ['p0', 'p1', 'p2', 'p3'] },
      { say: 'The rule for shortest job first: when the CPU frees up, run the shortest job that has already arrived. No interrupting.' },
      { say: 'Work out the average wait.', ask: { q: 'wait', prompt: 'What’s the average waiting time?', claimed: 'v:5' } }
    ],
    rule: 'Run the *shortest* job that has *arrived*.',
    variant: { data: { procs: [{ id: 'A', arrive: 0, burst: 5 }, { id: 'B', arrive: 1, burst: 2 }, { id: 'C', arrive: 2, burst: 6 }], policy: 'sjf' }, ask: { q: 'wait', prompt: 'Average waiting time?' }, say: 'New jobs, same rule, on your own.' },
    sayBack: { prompt: 'In one line: how does shortest job first pick?', checklist: [
      { id: 'short', label: 'Shortest burst', any: ['shortest', 'smallest', 'least time', 'quickest'] },
      { id: 'arr', label: 'Only among arrived jobs', any: ['arrived', 'ready', 'waiting', 'available'] },
      { id: 'nonp', label: 'Doesn’t interrupt', any: ['finish', 'no interrupt', 'non preemptive', 'nonpreemptive', 'runs to'] }
    ] }
  }),
  s({
    card: 'sql', kind: 'table', title: 'What comes back?',
    data: { name: 'students', cols: ['name', 'year', 'cgpa'], rows: [['Asha', 2, 8.4], ['Dev', 3, 7.9], ['Ira', 3, 8], ['Kabir', 4, 9.1], ['Noor', 2, 6.8]], where: { col: 'cgpa', op: '>=', value: 8 } },
    beats: [
      { say: 'Backend rounds test SQL early. A WHERE clause is the first thing they check you can read.' },
      { say: 'A table of five students, and one query.', draw: ['q', 'h0', 'h1', 'h2'] },
      { say: 'The rule: WHERE tests every row on its own. A row comes back only if the test is true for it. Watch the edges.' },
      { say: 'How many rows come back?', ask: { q: 'count', prompt: 'How many rows does this return?', claimed: 'v:3' } }
    ],
    rule: 'WHERE tests *each row* alone. Mind the *edge*.',
    variant: { data: { name: 'courses', cols: ['code', 'credits', 'sem'], rows: [['CS201', 4, 3], ['CS204', 4, 4], ['MA102', 3, 2], ['HS101', 2, 1]], where: { col: 'credits', op: '>', value: 3 } }, ask: { q: 'count', prompt: 'How many rows come back?' }, say: 'A new table. On your own: how many rows?' },
    sayBack: { prompt: 'In one line: what does WHERE do?', checklist: [
      { id: 'row', label: 'Row by row', any: ['each row', 'every row', 'row'] },
      { id: 'cond', label: 'Keeps rows where the test is true', any: ['true', 'match', 'condition', 'filter', 'keeps'] }
    ] }
  }),
  s({
    card: 'priority', kind: 'table', title: 'What do you build first?',
    data: { name: 'ideas', cols: ['idea', 'reach', 'impact', 'effort'], rows: [['Dark mode', 900, 1, 2], ['Exam planner', 400, 3, 3], ['Group study', 250, 2, 4], ['PYQ search', 600, 2, 2]], score: { mul: ['reach', 'impact'], div: 'effort' } },
    beats: [
      { say: 'Five interviews in, you have more ideas than weeks. A score keeps the loudest idea from winning.' },
      { say: 'Four ideas: how many people each reaches, how much it helps them, and how many weeks it takes.', draw: ['h0', 'h1', 'h2', 'h3'] },
      { say: 'The rule: reach times impact, divided by effort. Big reach alone doesn’t win.' },
      { say: 'Which idea scores highest?', ask: { q: 'top', prompt: 'Tap the idea to build first.', claimed: 'r3' } }
    ],
    rule: '*Reach × impact ÷ effort*. Highest goes first.',
    variant: { data: { name: 'ideas', cols: ['idea', 'reach', 'impact', 'effort'], rows: [['Reminders', 700, 1, 1], ['Mock tests', 300, 3, 2], ['Leaderboard', 800, 1, 3]], score: { mul: ['reach', 'impact'], div: 'effort' } }, title: 'Which idea goes first?', ask: { q: 'top', prompt: 'Tap the idea that goes first.' }, say: 'New ideas, and no help this time.' },
    sayBack: { prompt: 'In one line: how do you pick what to build first?', checklist: [
      { id: 'reach', label: 'Reach and impact', any: ['reach', 'impact', 'people'] },
      { id: 'effort', label: 'Divides by effort', any: ['effort', 'cost', 'time', 'divide'] }
    ] }
  }),
  s({
    card: 'unit', kind: 'equation', title: 'Is a customer worth it?',
    data: { name: 'LTV ÷ CAC', expr: 'price * margin * months / cac', vars: { price: 300, margin: 0.6, months: 10, cac: 600 }, traps: [{ expr: 'price * months / cac', why: 'That leaves out the margin. You only keep 60% of each payment.' }, { expr: 'price * margin / cac', why: 'That’s one month. A customer stays ten.' }] },
    beats: [
      { say: 'Before you spend on ads, check one number: does a customer bring in more than they cost to win?' },
      { say: 'A ₹300-a-month plan. You keep 60% after costs, people stay about 10 months, and winning one costs ₹600.', draw: ['f', 'v0', 'v1', 'v2', 'v3'] },
      { say: 'The rule: lifetime value is what you keep per month times how long they stay. Divide by what it cost to win them. Above 3 is healthy.' },
      { say: 'Work it out.', ask: { q: 'value', prompt: 'What’s LTV ÷ CAC?', claimed: 'v:3' } }
    ],
    rule: 'Healthy when *LTV ÷ CAC* is *3* or more.',
    variant: { data: { name: 'LTV ÷ CAC', expr: 'price * margin * months / cac', vars: { price: 200, margin: 0.5, months: 12, cac: 400 }, traps: [{ expr: 'price * months / cac', why: 'That leaves out the margin.' }] }, ask: { q: 'value', prompt: 'LTV ÷ CAC?' }, say: 'A cheaper plan. On your own.' },
    sayBack: { prompt: 'In one line: when is a customer worth winning?', checklist: [
      { id: 'ltv', label: 'Lifetime value', any: ['lifetime', 'ltv', 'over time', 'months'] },
      { id: 'cac', label: 'Against acquisition cost', any: ['cac', 'cost to', 'acquisition', 'win them', 'acquire'] },
      { id: 'margin', label: 'Uses margin', any: ['margin', 'keep', 'profit'] }
    ] }
  }),
  s({
    card: 'evalmodel', kind: 'equation', title: 'How good is the model?',
    data: { name: 'Precision', expr: 'tp / (tp + fp)', vars: { tp: 40, fp: 10, fn: 30 }, traps: [{ expr: 'tp / (tp + fn)', why: 'That’s recall: of the real cases, how many it found. Precision asks: of the ones it flagged, how many were right.' }, { expr: 'tp / tp + fp', why: 'Brackets first. Divide by the whole of tp + fp.' }] },
    beats: [
      { say: 'Accuracy hides a lot. Precision is the question an interviewer actually asks.' },
      { say: 'A spam filter flagged 50 emails. 40 were spam, 10 weren’t, and it missed 30 spam emails.', draw: ['f', 'v0', 'v1', 'v2'] },
      { say: 'The rule: precision asks, of what it flagged, how much was right. True positives over everything it flagged.' },
      { say: 'What’s the precision?', ask: { q: 'value', prompt: 'Precision = ?', claimed: 'v:0.8' } }
    ],
    rule: 'Precision: of the *flagged*, how many were *right*.',
    variant: { data: { name: 'Precision', expr: 'tp / (tp + fp)', vars: { tp: 18, fp: 2, fn: 12 }, traps: [{ expr: 'tp / (tp + fn)', why: 'That’s recall.' }] }, ask: { q: 'value', prompt: 'Precision = ?' }, say: 'A new model. No help.' },
    sayBack: { prompt: 'In one line: what does precision measure?', checklist: [
      { id: 'flag', label: 'Of what it flagged', any: ['flagged', 'predicted', 'said yes', 'positive'] },
      { id: 'right', label: 'How many were right', any: ['right', 'correct', 'true'] }
    ] }
  }),
  s({
    card: 'linalg', kind: 'matrix', title: 'One cell of a product',
    data: { a: [[2, 1], [0, 3]], b: [[1, 4], [5, 2]] },
    beats: [
      { say: 'Every layer of a neural network is a matrix product. Get one cell right and you have the whole idea.' },
      { say: 'A is 2 by 2, B is 2 by 2.', draw: ['a0_0', 'a0_1', 'a1_0', 'a1_1', 'x', 'b0_0', 'b0_1', 'b1_0', 'b1_1', 'eq', 'A', 'B'] },
      { say: 'The rule: a row of A goes across, a column of B goes down. Multiply the pairs and add.' },
      { say: 'Top-right cell of the product?', ask: { q: 'cell', at: [0, 1], prompt: 'What goes in row 1, column 2?', claimed: 'v:10' } }
    ],
    rule: 'A *row* times a *column*, pair by pair, added.',
    variant: { data: { a: [[1, 2, 0], [3, 1, 1]], b: [[2, 1], [0, 1], [4, 3]] }, ask: { q: 'cell', at: [1, 0], prompt: 'Row 2, column 1?' }, say: 'Bigger matrices. On your own.' },
    sayBack: { prompt: 'In one line: how do you get one cell of A times B?', checklist: [
      { id: 'row', label: 'Row of A', any: ['row'] },
      { id: 'col', label: 'Column of B', any: ['column', 'col'] },
      { id: 'sum', label: 'Multiply and add', any: ['add', 'sum', 'dot'] }
    ] }
  }),
  s({
    card: 'contrast', kind: 'contrast', title: 'Can everyone read this?',
    data: { fg: '#8a8a8a', bg: '#ffffff', size: 'body', sample: 'Your next class starts in 10 minutes' },
    beats: [
      { say: 'Grey text on white looks calm in a mockup. On a cheap phone in sunlight, nobody can read it.' },
      { say: 'Body text, mid grey on white.', draw: ['sw', 'meta'] },
      { say: 'The rule: body text needs a contrast ratio of 4.5 to 1. Large text needs 3 to 1. Measure it, don’t eyeball it.' },
      { say: 'Does it pass?', ask: { q: 'pass', prompt: 'Does this pass WCAG AA?', claimed: 'fail' } }
    ],
    rule: 'Body text needs *4.5:1*, large text *3:1*.',
    variant: { data: { fg: '#ffffff', bg: '#2f6fd6', size: 'large', sample: 'Start, 10 min' }, ask: { q: 'pass', prompt: 'Pass or fail?' }, say: 'A button label, large text. On your own.' },
    sayBack: { prompt: 'In one line: how do you know text is readable enough?', checklist: [
      { id: 'ratio', label: 'Contrast ratio', any: ['ratio', 'contrast'] },
      { id: 'num', label: 'Knows the bar', any: ['4.5', '3 to 1', '3:1', 'aa'] }
    ] }
  }),
  /* BRD-21: one stock scene for each component of the wider library. */
  s({
    card: 'problem', kind: 'quote', title: 'Which line is the problem?',
    data: { who: 'A second-year, on planning study time', lines: [
      { text: 'I wish there was one app for all my notes', kind: 'wish' },
      { text: 'Most planners are honestly too cluttered', kind: 'opinion' },
      { text: 'Last mid-sem I lost two days hunting old PDFs', kind: 'pain' },
      { text: 'I use my phone more than my laptop', kind: 'fact' }
    ] },
    beats: [
      { say: 'Every pitch starts from a problem. Pick the wrong line and the rest is built on sand.' },
      { say: 'Here’s one interview, four lines. They all sound useful.', draw: ['who', 'q0', 't0', 'q1', 't1', 'q2', 't2', 'q3', 't3'] },
      { say: 'The rule: a <f ref="q0">wish</f> isn’t a problem, and neither is an <f ref="q1">opinion</f>. Look for something that already happened and cost them.' },
      { say: 'Which line is the real problem?', ask: { q: 'problem', prompt: 'Tap the line that names a real problem.', claimed: 'q2' } }
    ],
    rule: 'A problem is *past behaviour* with a *cost*.',
    variant: { data: { who: 'A shop owner, on billing', lines: [
      { text: 'Last month I missed ₹4,000 in unpaid tabs', kind: 'pain' },
      { text: 'A smarter app would really help me', kind: 'wish' },
      { text: 'I take cash and UPI both', kind: 'fact' },
      { text: 'Billing software is overpriced', kind: 'opinion' }
    ] }, title: 'Which line is the problem?', ask: { q: 'problem', prompt: 'Tap the real problem.' }, say: 'A different interview. On your own.' },
    sayBack: { prompt: 'In one line: how do you tell a real problem from a wish?', checklist: [
      { id: 'past', label: 'It already happened', any: ['happened', 'past', 'already', 'last', 'did'] },
      { id: 'cost', label: 'It cost them something', any: ['cost', 'lost', 'time', 'money', 'pain', 'hurt'] },
      { id: 'not', label: 'Not a wish or an opinion', any: ['wish', 'opinion', 'future', 'predict'] }
    ] }
  }),
  s({
    card: 'git', kind: 'timeline', title: 'What changed right before it broke?',
    data: { events: [
      { label: 'Build went red', date: '2026-03-14' },
      { label: 'Bumped the test runner', date: '2026-03-11' },
      { label: 'Merged login refactor', date: '2026-03-13' },
      { label: 'Renamed config keys', date: '2026-03-09' },
      { label: 'Tagged release 2.3', date: '2026-03-15' }
    ] },
    beats: [
      { say: 'A good review asks what changed right before it broke. The notes are rarely in order.' },
      { say: 'Five things on one repo, as someone jotted them down.', draw: ['e0', 'd0', 'e1', 'd1', 'e2', 'd2', 'e3', 'd3', 'e4', 'd4'] },
      { say: 'The rule: sort by the <f ref="d0">date</f>, then look one step back from the break.' },
      { say: 'Which change landed just before the build went red?', ask: { q: 'before', at: [0], prompt: 'Tap the change that landed just before the build went red.', claimed: 'e2' } }
    ],
    rule: 'Read the *dates*, not the *list order*.',
    variant: { data: { events: [
      { label: 'Pages slowed down', date: '2026-07-22' },
      { label: 'Added image upload', date: '2026-07-19' },
      { label: 'Fixed a typo', date: '2026-07-16' },
      { label: 'Switched the CDN', date: '2026-07-21' }
    ] }, title: 'What changed right before?', ask: { q: 'before', at: [0], prompt: 'Tap the change just before pages slowed down.' }, say: 'Another repo. No help this time.' },
    sayBack: { prompt: 'In one line: how do you find what changed right before a break?', checklist: [
      { id: 'sort', label: 'Sorts by date', any: ['sort', 'order', 'date', 'time'] },
      { id: 'back', label: 'Looks one step back', any: ['before', 'previous', 'back', 'last change'] }
    ] }
  }),
  s({
    card: 'pitch', kind: 'argument', title: 'Which reason is weakest?',
    data: { claim: 'Students will pay for exam notes', reasons: [
      { text: 'My roommate said he would', backing: 'one friend', kind: 'anecdote' },
      { text: '40 of 200 pre-ordered', backing: 'a live pre-order page', kind: 'data' },
      { text: 'Notes are always in demand', backing: 'nothing', kind: 'none' },
      { text: 'Most said they’d pay ₹99', backing: 'a survey of 60', kind: 'survey' }
    ] },
    beats: [
      { say: 'Judges poke at the weakest reason in a pitch, so find it before they do.' },
      { say: 'One claim, four reasons, and what each one stands on.', draw: ['claim', 'sp', 'l0', 'r0', 'b0', 'l1', 'r1', 'b1', 'l2', 'r2', 'b2', 'l3', 'r3', 'b3'] },
      { say: 'The rule: <f ref="b1">what people did</f> beats what they said. Even <f ref="r0">one story</f> beats nothing at all.' },
      { say: 'Which reason holds the claim up least?', ask: { q: 'weakest', prompt: 'Tap the weakest reason.', claimed: 'r2' } }
    ],
    rule: 'Weigh what *backs* a reason, not how it *sounds*.',
    variant: { data: { claim: 'Clubs need a shared calendar', reasons: [
      { text: '30 clashes last semester', backing: 'the events sheet', kind: 'data' },
      { text: 'Secretaries want it', backing: 'a poll of 25', kind: 'survey' },
      { text: 'One club lost a hall', backing: 'one story', kind: 'anecdote' }
    ] }, title: 'Which reason is weakest?', ask: { q: 'weakest', prompt: 'Tap the weakest reason.' }, say: 'A different pitch. On your own.' },
    sayBack: { prompt: 'In one line: how do you find the weakest reason in a pitch?', checklist: [
      { id: 'back', label: 'Looks at what backs it', any: ['back', 'evidence', 'source', 'proof', 'data'] },
      { id: 'did', label: 'Doing beats saying', any: ['did', 'behaviour', 'measured', 'said', 'survey'] },
      { id: 'weak', label: 'Nothing behind it is weakest', any: ['nothing', 'weakest', 'story', 'anecdote', 'none'] }
    ] }
  }),
  s({
    card: 'segments', kind: 'cases', title: 'Who do you sell to first?',
    data: { cols: [{ name: 'People' }, { name: 'Pays a month', unit: '₹' }], cases: [
      { name: 'Coaching', v: [12000, 300] }, { name: 'Hostels', v: [4000, 800] }, { name: 'Startups', v: [900, 2500] }
    ], must: { col: 1, op: '>=', value: 500 }, best: { col: 0, by: 'max' } },
    beats: [
      { say: 'First startups often chase the biggest crowd, and the biggest crowd often can’t pay.' },
      { say: 'Three groups you could sell to: how many there are, and what each pays a month.', draw: ['must', 'k0', 'k1', 'h0', 'c0_0', 'c0_1', 'h1', 'c1_0', 'c1_1', 'h2', 'c2_0', 'c2_1'] },
      { say: 'The rule: anything that fails the <f ref="must">must-have</f> is out, however <f ref="c0_0">big</f> it is.' },
      { say: 'Which group do you go after first?', ask: { q: 'pick', prompt: 'Tap the group to go after first.', claimed: 'h1' } }
    ],
    rule: 'Cut on the *must-have* first, then *compare*.',
    variant: { data: { cols: [{ name: 'People' }, { name: 'Pays a month', unit: '₹' }], cases: [
      { name: 'Gyms', v: [2500, 900] }, { name: 'Salons', v: [6000, 200] }, { name: 'Clinics', v: [300, 3000] }
    ], must: { col: 1, op: '>=', value: 600 }, best: { col: 0, by: 'max' } }, title: 'Who first?', ask: { q: 'pick', prompt: 'Tap the group to go after first.' }, say: 'A different market. On your own.' },
    sayBack: { prompt: 'In one line: how do you pick between segments?', checklist: [
      { id: 'must', label: 'Cuts on the must-have', any: ['must', 'afford', 'pay', 'budget', 'cut', 'filter'] },
      { id: 'then', label: 'Then compares the rest', any: ['then', 'biggest', 'most', 'compare', 'best'] }
    ] }
  }),
  s({
    card: 'mvp', kind: 'flow', title: 'Build it, fake it or wait?',
    data: { input: { label: 'Students asking a week', value: 40 }, checks: [{ op: '>=', value: 100, then: 'Build it' }, { op: '>=', value: 20, then: 'Fake it first' }], otherwise: 'Keep talking' },
    beats: [
      { say: 'Ten real users is the bar for this card. A rule like this decides what you build for them.' },
      { say: 'A founder wrote this down, so a busy week doesn’t decide for them.', draw: ['in', 'k0', 'y0', 'yt0', 'o0', 'n0', 'nt0', 'k1', 'y1', 'yt1', 'o1', 'n1', 'nt1', 'o2'] },
      { say: 'The rule: go from the <f ref="k0">top</f> down, and stop at the first check that says yes.' },
      { say: 'Forty students asked this week. Where does it end?', ask: { q: 'end', prompt: 'Tap where 40 a week ends up.', claimed: 'o1' } }
    ],
    rule: 'Stop at the *first yes*.',
    variant: { data: { input: { label: 'Pre-orders this month', value: 12 }, checks: [{ op: '>=', value: 50, then: 'Ship it' }, { op: '>=', value: 15, then: 'One more test' }], otherwise: 'Rethink it' }, title: 'Where does 12 end?', ask: { q: 'end', prompt: 'Tap where 12 pre-orders end up.' }, say: 'A different rule. On your own.' },
    sayBack: { prompt: 'In one line: how do you read a flowchart like this?', checklist: [
      { id: 'order', label: 'Checks in order', any: ['top', 'order', 'in turn', 'one by one', 'each check'] },
      { id: 'stop', label: 'Stops at the first yes', any: ['first yes', 'stop', 'first'] }
    ] }
  }),
  s({
    card: 'gtm', kind: 'chart', title: 'Which week moved?',
    data: { title: 'Signups a week after launch', points: [{ label: 'Wk 1', v: 40 }, { label: 'Wk 2', v: 55 }, { label: 'Wk 3', v: 140 }, { label: 'Wk 4', v: 150 }, { label: 'Wk 5', v: 175 }] },
    beats: [
      { say: 'You keep asking which post worked. The chart already says, if you read rises, not heights.' },
      { say: 'Five weeks of signups after a campus launch.', draw: ['title', 'c0', 'v0', 'x0', 'c1', 'v1', 'x1', 'c2', 'v2', 'x2', 'c3', 'v3', 'x3', 'c4', 'v4', 'x4'] },
      { say: 'The rule: the <f ref="c4">tallest column</f> isn’t the news. The jump from the column before is.' },
      { say: 'Which week rose the most?', ask: { q: 'rise', prompt: 'Tap the week that rose most from the week before.', claimed: 'r2' } }
    ],
    rule: 'A *rise* is the change from the *last* column.',
    variant: { data: { title: 'Daily active users', points: [{ label: 'Mon', v: 300 }, { label: 'Tue', v: 320 }, { label: 'Wed', v: 260 }, { label: 'Thu', v: 400 }, { label: 'Fri', v: 420 }, { label: 'Sat', v: 380 }] }, title: 'Which day rose most?', ask: { q: 'rise', prompt: 'Tap the day that rose most from the day before.' }, say: 'A new chart. On your own.' },
    sayBack: { prompt: 'In one line: how do you find the week that moved most?', checklist: [
      { id: 'diff', label: 'Takes the change', any: ['change', 'difference', 'minus', 'subtract', 'jump', 'rise'] },
      { id: 'before', label: 'From the one before', any: ['before', 'previous', 'last week', 'prior'] }
    ] }
  }),
  s({
    card: 'arrays', kind: 'code', title: 'What does this print?',
    data: { acc: 0, from: 1, to: 6, step: 1, only: 'even', op: '+', term: 'i*i' },
    beats: [
      { say: 'Loops over arrays are in every online test, and the trap is nearly always the same line.' },
      { say: 'Five lines of Python. No computer: we run it by hand.', draw: ['L0', 'L1', 'L2', 'L3', 'L4'] },
      { say: 'The rule: <f ref="L1">range</f> stops before its end. The <f ref="L2">if</f> lets only even numbers through.' },
      { say: 'So what does it print?', ask: { q: 'output', prompt: 'What does this print?', claimed: 'v:20' } }
    ],
    rule: '*range* stops *before* the end.',
    variant: { data: { acc: 1, from: 1, to: 5, step: 1, op: '*', term: '2*i' }, title: 'What does this one print?', ask: { q: 'output', prompt: 'What does it print?' }, say: 'A new loop. On your own.' },
    sayBack: { prompt: 'In one line: how do you work out what a loop prints?', checklist: [
      { id: 'trace', label: 'Traces each pass', any: ['trace', 'each', 'one at a time', 'step', 'by hand'] },
      { id: 'range', label: 'Knows where range stops', any: ['before', 'stops', 'exclusive', 'excludes', 'not included'] }
    ] }
  }),
  s({
    card: 'bfs', kind: 'graph', title: 'Who does breadth-first visit next?',
    data: { nodes: ['A', 'B', 'C', 'D', 'E', 'F', 'G'], edges: [['A', 'B'], ['A', 'C'], ['B', 'D'], ['B', 'E'], ['C', 'F'], ['E', 'F'], ['D', 'G']], start: 'A', order: 'bfs' },
    beats: [
      { say: 'Graph traversal is in every placement test, and breadth-first is the one people rush.' },
      { say: 'Seven places and the roads between them. We start at A and take neighbours in A to Z order.', draw: ['nA', 'eA_B', 'eA_C', 'nB', 'nC', 'eB_D', 'eB_E', 'eC_F', 'nD', 'nE', 'nF', 'eE_F', 'eD_G', 'nG', 'seq'] },
      { say: 'The rule: breadth-first finishes every node one step from <f ref="nA">A</f> before it goes two steps. A queue keeps that order.', mark: ['nA'] },
      { say: 'A goes first, then B. Who comes next?', ask: { q: 'next', at: [2], prompt: 'A, then B. Tap the node visited next.', claimed: 'nC' } }
    ],
    rule: 'Finish one *level* before the next: a *queue*.',
    variant: { data: { nodes: ['P', 'Q', 'R', 'S', 'T', 'U'], edges: [['P', 'Q'], ['P', 'R'], ['Q', 'S'], ['R', 'T'], ['R', 'U'], ['S', 'T']], start: 'P', order: 'bfs' }, title: 'Which node is visited 4th?', ask: { q: 'kth', at: [4], prompt: 'Tap the node breadth-first visits 4th.' }, say: 'A new map. On your own this time.' },
    sayBack: { prompt: 'In one line: how does breadth-first pick the next node?', checklist: [
      { id: 'queue', label: 'Uses a queue, first in first out', any: ['queue', 'first in', 'fifo', 'in line', 'oldest'] },
      { id: 'level', label: 'Nearest level first', any: ['level', 'layer', 'one step', 'nearest', 'closest', 'neighbour', 'neighbor'] }
    ] }
  }),
  s({
    card: 'sorting', kind: 'sort', title: 'One pass of bubble sort',
    data: { algo: 'bubble', nums: [5, 2, 8, 1, 9, 3] },
    beats: [
      { say: 'Sorting traces turn up in every DSA quiz, and a single pass is where the marks slip.' },
      { say: 'Six numbers, and bubble sort about to make its first pass.', draw: ['algo', 'l0', 'c0', 'c1', 'c2', 'c3', 'c4', 'c5'] },
      { say: 'The rule: walk left to right and swap any two neighbours that are out of order. The biggest rides all the way to the end.', mark: ['c4'] },
      { say: 'Run pass 1 in your head.', ask: { q: 'pass', at: [1], prompt: 'What does the array look like after pass 1?', claimed: 'a:2,5,1,8,3,9' } }
    ],
    rule: 'Swap *neighbours* out of order. The *biggest* rides right.',
    variant: { data: { algo: 'bubble', nums: [4, 7, 3, 6, 1] }, title: 'What’s left after pass 2?', ask: { q: 'pass', at: [2], prompt: 'Pick the array after pass 2.' }, say: 'New numbers, two passes, no help.' },
    sayBack: { prompt: 'In one line: what does one pass of bubble sort do?', checklist: [
      { id: 'adj', label: 'Compares neighbours', any: ['neighbour', 'neighbor', 'adjacent', 'next to', 'pair'] },
      { id: 'swap', label: 'Swaps when out of order', any: ['swap', 'out of order', 'bigger', 'larger', 'exchange'] },
      { id: 'end', label: 'The biggest ends up last', any: ['end', 'last', 'right', 'biggest', 'largest'] }
    ] }
  }),
  s({
    card: 'probability', kind: 'probtree', title: 'What are the chances you’re late?',
    data: { first: [{ label: 'Rain', p: '3/10' }, { label: 'Dry', p: '7/10' }], second: [[{ label: 'Late', p: '1/2' }, { label: 'On time', p: '1/2' }], [{ label: 'Late', p: '1/5' }, { label: 'On time', p: '4/5' }]] },
    beats: [
      { say: 'A probability tree is a sure question in the stats quiz, and the two steps get mixed up every time.' },
      { say: 'First, does it rain? Then, are you late? Each branch carries its chance.', draw: ['root', 'ea0', 'pa0', 'a0', 'ea1', 'pa1', 'a1', 'eb0_0', 'pb0_0', 'b0_0', 'eb0_1', 'pb0_1', 'b0_1', 'eb1_0', 'pb1_0', 'b1_0', 'eb1_1', 'pb1_1', 'b1_1'] },
      { say: 'The rule: multiply along a path. When an outcome sits on more than one path, like <f ref="b0_0">Late</f>, add the paths.' },
      { say: 'So how likely is it that you’re late?', ask: { q: 'event', at: [0], prompt: 'What’s the chance you’re late?', claimed: 'f:29/100' } }
    ],
    rule: 'Multiply *along* a path, add *across* paths.',
    variant: { data: { first: [{ label: 'Bus', p: '2/3' }, { label: 'Auto', p: '1/3' }], second: [[{ label: 'Late', p: '1/4' }, { label: 'On time', p: '3/4' }], [{ label: 'Late', p: '1/2' }, { label: 'On time', p: '1/2' }]] }, title: 'Bus or auto: how likely is late?', ask: { q: 'event', at: [0], prompt: 'What’s the chance you’re late?' }, say: 'A new commute. On your own.' },
    sayBack: { prompt: 'In one line: how do you get a chance from a tree?', checklist: [
      { id: 'mul', label: 'Multiplies along a path', any: ['multiply', 'times', 'product', '×', 'along'] },
      { id: 'add', label: 'Adds the paths that fit', any: ['add', 'sum', 'plus', 'across', 'both paths'] }
    ] }
  }),
  s({
    card: 'precision', kind: 'confusion', title: 'How precise is the spam filter?',
    data: { pos: 'Spam', tp: 40, fp: 10, fn: 20, tn: 130 },
    beats: [
      { say: 'Every ML interview asks for precision off a confusion matrix, and recall is the answer people give by mistake.' },
      { say: 'A spam filter ran on 200 emails. Here’s what it flagged against what really was spam.', draw: ['hp', 'hn', 'rp', 'rn', 'tp', 'fn', 'fp', 'tn'] },
      { say: 'The rule: precision only looks at the <f ref="hp">flagged column</f>. Of everything flagged, how much really was spam?', mark: ['tp', 'fp'] },
      { say: 'Work it out.', ask: { q: 'precision', prompt: 'What’s the filter’s precision?', claimed: 'v:0.8' } }
    ],
    rule: 'Precision: of what you *flagged*, how much was *right*.',
    variant: { data: { pos: 'Fraud', tp: 18, fp: 12, fn: 6, tn: 164 }, title: 'How precise is the fraud check?', ask: { q: 'precision', prompt: 'What’s the precision?' }, say: 'A fraud check this time. No help.' },
    sayBack: { prompt: 'In one line: what does precision measure?', checklist: [
      { id: 'flag', label: 'Out of what was flagged', any: ['flagged', 'predicted', 'said yes', 'called', 'positive'] },
      { id: 'right', label: 'How many were right', any: ['right', 'correct', 'true positive', 'really', 'actually'] }
    ] }
  })
]

/** The deep cards (SCP-13) with no stock scene yet; they need components we haven't built. */
export const NOT_YET = [
  { card: 'hierarchy', title: 'Visual hierarchy', needs: 'a screen component (edit a mock layout, measured in code)' }
]

export const stockFor = (card: string) => STOCK.find((x) => x.card === card)
