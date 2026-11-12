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
      { say: 'The whole rule: smaller goes left, bigger goes right. At every node, not just the top.', mark: ['n8'] },
      { say: 'Now 7 arrives. Where does it land?', ask: { q: 'place', prompt: 'Tap where 7 goes.', claimed: 's6R' } }
    ],
    rule: 'Smaller goes left, bigger goes right, at every node on the way down.',
    variant: { data: { keys: [20, 12, 30, 25, 40], insert: 27 }, ask: { q: 'place', prompt: 'Where does 27 go?' }, say: 'A new tree, no help this time. Where does 27 go?' },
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
      { say: 'The rule: compare the share each step keeps, not the raw drop. Big numbers shrink the most just by being big.' },
      { say: 'Which step leaks worst?', ask: { q: 'leak', prompt: 'Tap the step that loses the biggest share.', claimed: 't2' } }
    ],
    rule: 'Find the step that keeps the smallest share of the people who reached it. Fix that one first.',
    variant: { data: { stages: [{ label: 'Saw the ad', n: 5000 }, { label: 'Opened', n: 900 }, { label: 'Paid', n: 600 }] }, ask: { q: 'leak', prompt: 'Which step leaks worst?' }, say: 'A different product. On your own: where’s the leak?' },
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
      { say: 'The rule: go down until the base case answers, then multiply your way back up.', mark: ['f3'] },
      { say: 'So what does the top call return?', ask: { q: 'value', prompt: 'What does factorial(4) return?', claimed: 'v:24' } }
    ],
    rule: 'Calls stack up until the base case answers; then each frame finishes on the way back up.',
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
    rule: 'When the CPU frees up, run the shortest job that has arrived. Wait = finish − arrival − burst.',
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
    rule: 'WHERE tests each row on its own; only rows where the test is true come back. Mind >= versus >.',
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
    rule: 'Score = reach × impact ÷ effort. Build the highest score first.',
    variant: { data: { name: 'ideas', cols: ['idea', 'reach', 'impact', 'effort'], rows: [['Reminders', 700, 1, 1], ['Mock tests', 300, 3, 2], ['Leaderboard', 800, 1, 3]], score: { mul: ['reach', 'impact'], div: 'effort' } }, ask: { q: 'top', prompt: 'Which first?' }, say: 'New ideas, no help: which goes first?' },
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
    rule: 'LTV = price × margin × months. Healthy when LTV ÷ CAC is 3 or more.',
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
    rule: 'Precision = TP ÷ (TP + FP): of what it flagged, how much was right.',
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
    rule: 'Cell (r, c) of A·B = row r of A times column c of B, pair by pair, added.',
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
    rule: 'Body text needs 4.5 : 1, large text 3 : 1. Measure the ratio; your screen lies.',
    variant: { data: { fg: '#ffffff', bg: '#2f6fd6', size: 'large', sample: 'Start, 10 min' }, ask: { q: 'pass', prompt: 'Pass or fail?' }, say: 'A button label, large text. On your own.' },
    sayBack: { prompt: 'In one line: how do you know text is readable enough?', checklist: [
      { id: 'ratio', label: 'Contrast ratio', any: ['ratio', 'contrast'] },
      { id: 'num', label: 'Knows the bar', any: ['4.5', '3 to 1', '3:1', 'aa'] }
    ] }
  })
]

/** The deep cards (SCP-13) with no stock scene yet; they need components we haven't built. */
export const NOT_YET = [
  { card: 'problem', title: 'Framing a problem', needs: 'a quote component (pick the real problem out of an interview)' },
  { card: 'hierarchy', title: 'Visual hierarchy', needs: 'a screen component (edit a mock layout, measured in code)' }
]

export const stockFor = (card: string) => STOCK.find((x) => x.card === card)
