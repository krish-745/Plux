/**
 * Recorded lessons for the mock server, in the backend's script shape (board/schema.py). The ten are the backend's
 * stock lessons (board/stock.py) with the same data. The search-tree lesson, which leads the demo, is the full script:
 * it uses every command the contract has (layout, write in all six kinds, draw, step, mark, point, zoom, say, ask,
 * variant, cite, checkpoint) so the Board can be checked against all of them with the backend down.
 *
 * Lines use the backend's focus tags: `<f ref="example.node:8">left</f>`.
 */
import type { BackendComponent } from './types'

type Raw = Record<string, unknown> & { command: string }
export interface Script { v: 1; skill_id: string; title: string; beats: { name: string; commands: Raw[] }[] }

const ask = (kind: string): Raw => ({ command: 'board_ask', component_id: 'example', ask: kind })
const say = (text: string): Raw => ({ command: 'board_say', text })

function lesson(skill: string, title: string, data: BackendComponent, variant: BackendComponent, rule: string, kind = 'fill', lines: string[] = []): Script {
  return {
    v: 1,
    skill_id: skill,
    title,
    beats: [
      { name: 'placement', commands: [{ command: 'board_layout', template: 'single' }, { command: 'board_draw', id: 'example', slot: 'main', data }, ask(kind)] },
      { name: 'build', commands: [{ command: 'board_point', target: 'example' }, ...lines.map(say), { command: 'board_write', id: 'rule', near: 'example', style: 'rule', content: rule }] },
      { name: 'transfer', commands: [{ command: 'board_clear', region: 'all', keep: ['example'] }, { command: 'board_variant', component_id: 'example', data: variant }, ask(kind)] }
    ]
  }
}

const funnel = (...s: [string, number][]): BackendComponent => ({ component: 'funnel', stages: s.map(([label, count]) => ({ label, count })) })
const schedule = (...j: [string, number, number][]): BackendComponent => ({ component: 'schedule', processes: j.map(([label, arrive, burst]) => ({ label, arrive, burst })) })
const table = (columns: string[], rows: [string, number[]][], op: 'at_least' | 'greater_than' | 'reach_impact_effort', threshold = 0): BackendComponent => ({ component: 'table', columns, rows: rows.map(([label, values]) => ({ label, values })), op, threshold })

/** The demo lesson: every command, in a legal order (placement first, transfer last, asks end graded beats). */
const BST: Script = {
  v: 1,
  skill_id: 'bst_search_insert',
  title: 'Where does a new key go?',
  beats: [
    {
      name: 'placement',
      commands: [
        { command: 'board_layout', template: 'split' },
        { command: 'board_draw', id: 'example', slot: 'left', data: { component: 'tree', keys: [8, 3, 10, 1, 6], insert: 7 } },
        { command: 'board_write', id: 'goal', slot: 'right', kind: 'callout', content: 'Backend interviews ask this in round one.' },
        say('Before I teach it, one question. Where does 7 go?'),
        ask('choose')
      ]
    },
    {
      name: 'why',
      commands: [
        { command: 'board_checkpoint', name: 'opened' },
        say('You missed this one twice yesterday, so let’s fix it for good.'),
        { command: 'board_write', id: 'said', slot: 'right', kind: 'quote', content: 'I always go left at the root and get lost.' }
      ]
    },
    {
      name: 'build',
      commands: [
        { command: 'board_point', target: 'example.node:8', hold_ms: 900 },
        say('Each key starts at <f ref="example.node:8">the top</f> and compares on the way down.'),
        { command: 'board_step', component_id: 'example', op: 'insert', value: 12 },
        say('12 is bigger than 8 and bigger than <f ref="example.node:10">10</f>, so it goes right twice.'),
        { command: 'board_write', id: 'steps', slot: 'right', kind: 'list', content: 'Start at the root\nCompare with the key\nGo left or right, then repeat' }
      ]
    },
    {
      name: 'rule',
      commands: [
        { command: 'board_write', id: 'rule', near: 'example', style: 'rule', content: 'Smaller goes *left*. Bigger goes *right*.' },
        { command: 'board_mark', target: 'example.node:3', style: 'circle' },
        { command: 'board_zoom', target: 'example.node:3', scale: 1.5, ms: 300 },
        say('At <f ref="example.node:3">3</f>, 7 is bigger, so it turns right.'),
        { command: 'board_write', id: 'cmp', slot: 'right', kind: 'math', content: '7 < 8,  7 > 3,  7 > 6' },
        { command: 'board_write', id: 'code', slot: 'right', kind: 'code', content: 'node = node.left if key < node.key else node.right' },
        { command: 'board_cite', citation_id: 'notes:unit3-bst' }
      ]
    },
    {
      name: 'your_turn',
      commands: [
        { command: 'board_zoom', reset: true },
        { command: 'board_mark', target: 'rule', style: 'underline' },
        say('Your turn. Tap where 7 goes.'),
        ask('choose')
      ]
    },
    {
      name: 'transfer',
      commands: [
        { command: 'board_clear', region: 'all', keep: ['example'] },
        { command: 'board_checkpoint', name: 'on-your-own' },
        { command: 'board_variant', component_id: 'example', data: { component: 'tree', keys: [20, 12, 30, 25, 40], insert: 27 } },
        { command: 'board_write', id: 'alone', slot: 'right', kind: 'text', style: 'muted', content: 'No hints on this one. It counts as proof.' },
        say('A new tree, no help this time.'),
        ask('choose')
      ]
    }
  ]
}

export const MOCK_SCRIPTS: Script[] = [
  BST,
  lesson('fnd_aarrr_funnel', 'Where is the leak?', funnel(['Visited', 2000], ['Signed up', 800], ['Tried it', 520], ['Came back', 130]), funnel(['Saw the ad', 5000], ['Opened', 900], ['Paid', 600]), 'Compare the *share* each step keeps.', 'choose', ['Each bar is how many people reached that step.', 'Big numbers shrink the most just by being big.']),
  lesson('recursion_call_stack', 'What does the top call return?', { component: 'stack', function: 'factorial', n: 4 }, { component: 'stack', function: 'sum', n: 5 }, 'Down to the *base case*, then back *up*.', 'fill', ['Each call waits on the one below it.', 'Go down until the base case answers, then multiply back up.']),
  lesson('fcfs_sjf_srtf', 'Shortest job first', schedule(['P1', 0, 7], ['P2', 1, 3], ['P3', 2, 1], ['P4', 3, 4]), schedule(['A', 0, 5], ['B', 1, 2], ['C', 2, 6]), 'Run the *shortest* job that has *arrived*.', 'fill', ['When the CPU frees up, run the shortest job that has arrived.']),
  lesson('sql_select_where', 'What comes back?', table(['credits', 'term'], [['A', [4, 2]], ['B', [3, 2]], ['C', [2, 3]], ['D', [4, 3]]], 'at_least', 3), table(['credits', 'term'], [['E', [2, 3]], ['F', [4, 3]], ['G', [3, 2]]], 'greater_than', 3), 'WHERE tests *each row* alone.', 'fill', ['WHERE tests every row on its own. Watch the edges.']),
  lesson('fnd_prioritising_rice', 'What do you build first? Assume equal confidence.', table(['reach', 'impact', 'effort'], [['Dark mode', [900, 1, 2]], ['Exam planner', [400, 3, 3]], ['Group study', [250, 2, 4]], ['Search', [600, 2, 2]]], 'reach_impact_effort'), table(['reach', 'impact', 'effort'], [['Reminders', [700, 1, 1]], ['Mock tests', [300, 3, 2]], ['Leaderboard', [800, 1, 3]]], 'reach_impact_effort'), '*Reach × impact ÷ effort*. Highest goes first.', 'choose', ['Reach times impact, divided by effort. Big reach alone doesn’t win.']),
  lesson('fnd_ltv_cac_ratio', 'Is a customer worth it?', { component: 'equation', formula: 'ltv_cac', values: [300, 60, 10, 600] }, { component: 'equation', formula: 'ltv_cac', values: [200, 50, 12, 300] }, 'Compare *lifetime margin* to the *acquisition cost*.', 'fill', ['What you keep each month, times how long they stay, against what it cost to win them.']),
  lesson('classification_metrics', 'How precise is the model?', { component: 'equation', formula: 'precision', values: [40, 10] }, { component: 'equation', formula: 'precision', values: [18, 2] }, 'Of the *flagged*, how many were *right*?', 'fill', ['Precision asks: of what it flagged, how much was right.']),
  lesson('x_matrix_multiplication', 'One cell of a product', { component: 'matrix', a: [[2, 1], [0, 3]], b: [[1, 4], [5, 2]], row: 0, column: 1 }, { component: 'matrix', a: [[1, 2], [3, 1]], b: [[2, 1], [0, 1]], row: 1, column: 0 }, 'Pair a *row* with a *column*. Multiply. Add.', 'fill', ['A row of A goes across, a column of B goes down. Multiply the pairs and add.']),
  lesson('des_wcag_contrast_ratios', 'Can everyone read this?', { component: 'contrast', foreground: '#8a8a8a', background: '#ffffff', size: 'body' }, { component: 'contrast', foreground: '#ffffff', background: '#2f6fd6', size: 'large' }, 'Measure *contrast* against the text size.', 'choose', ['Body text needs more contrast than large text. Measure it, don’t eyeball it.'])
]

/** Words that pick a lesson from what the student typed, when the mock stands in for the agent. */
export const MOCK_TOPICS: [RegExp, string][] = [
  [/\b(bst|search tree|binary|tree|key)\b/i, 'bst_search_insert'],
  [/\b(funnel|leak|aarrr|signup|conversion)/i, 'fnd_aarrr_funnel'],
  [/\b(recurs|factorial|call stack|stack)/i, 'recursion_call_stack'],
  [/\b(schedul|sjf|fcfs|cpu|process)/i, 'fcfs_sjf_srtf'],
  [/\b(sql|where|select|query|database)/i, 'sql_select_where'],
  [/\b(rice|priorit|build first|roadmap)/i, 'fnd_prioritising_rice'],
  [/\b(ltv|cac|unit econ|customer worth)/i, 'fnd_ltv_cac_ratio'],
  [/\b(precision|recall|classif|metric)/i, 'classification_metrics'],
  [/\b(matri|linear algebra|product)/i, 'x_matrix_multiplication'],
  [/\b(contrast|wcag|accessib|readab)/i, 'des_wcag_contrast_ratios']
]
