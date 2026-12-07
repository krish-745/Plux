/**
 * Test-out questions (CARD-12): three of rising difficulty, enough to prove a card in one sitting.
 * The right answer is fixed here and checked by code, never by a model. Sample content for the cards on screen.
 */
export interface Question { q: string; options: string[]; right: number; level: 'Easy' | 'Medium' | 'Hard' }

export const TEST_OUT: Record<string, Question[]> = {
  arrays: [
    { level: 'Easy', q: 'a = [4, 9, 1, 7]. What is a[2]?', options: ['9', '1', '7'], right: 1 },
    { level: 'Medium', q: 'Reversing an array of n items in place takes how many swaps?', options: ['n', 'n / 2', 'n²'], right: 1 },
    { level: 'Hard', q: 'Two sorted arrays of n items each merge into one sorted array in…', options: ['n log n steps', '2n steps', 'n² steps'], right: 1 }
  ],
  recursion: [
    { level: 'Easy', q: 'What stops a recursive function from calling itself forever?', options: ['A base case', 'A global counter', 'The compiler'], right: 0 },
    { level: 'Medium', q: 'f(n) = n + f(n − 1), with f(0) = 0. What is f(4)?', options: ['4', '10', '24'], right: 1 },
    { level: 'Hard', q: 'Naive recursive Fibonacci makes roughly how many calls for fib(n)?', options: ['n', 'n²', 'Exponential in n'], right: 2 }
  ],
  bst: [
    { level: 'Easy', q: 'In a search tree, where do keys smaller than the root go?', options: ['Left', 'Right', 'Either side'], right: 0 },
    { level: 'Medium', q: 'Insert 7 into the tree 8 → (3 → 1, 6). Where does it land?', options: ['Left of 8', 'Right of 6', 'Right of 8'], right: 1 },
    { level: 'Hard', q: 'Inserting 1, 2, 3, 4, 5 in that order gives a tree of what height?', options: ['3', '5', '2'], right: 1 }
  ],
  sched: [
    { level: 'Easy', q: 'Which scheduler runs the job that arrived first?', options: ['FCFS', 'Round robin', 'Shortest job first'], right: 0 },
    { level: 'Medium', q: 'Which policy gives the lowest average waiting time when job lengths are known?', options: ['FCFS', 'Shortest job first', 'Round robin'], right: 1 },
    { level: 'Hard', q: 'Round robin with a very large time slice behaves like…', options: ['Shortest job first', 'Priority scheduling', 'FCFS'], right: 2 }
  ],
  graphs: [
    { level: 'Easy', q: 'Which search uses a queue?', options: ['Breadth-first', 'Depth-first', 'Binary search'], right: 0 },
    { level: 'Medium', q: 'Shortest path on an unweighted graph: which is enough?', options: ['DFS', 'BFS', 'Sorting the edges'], right: 1 },
    { level: 'Hard', q: 'A graph with a cycle can never have…', options: ['A spanning tree', 'A topological order', 'An adjacency list'], right: 1 }
  ],
  interviews: [
    { level: 'Easy', q: 'Which question leads the witness?', options: ['“Would you use an app for this?”', '“Tell me about the last time this happened.”', '“What did you try?”'], right: 0 },
    { level: 'Medium', q: 'Three people said they’d pay. What’s the strongest next step?', options: ['Build it', 'Ask them to pre-order', 'Ask three more'], right: 1 },
    { level: 'Hard', q: 'Your notes say “users hate onboarding”. What’s missing?', options: ['Nothing', 'What they did, not what they felt', 'A bigger sample'], right: 1 }
  ],
  metrics: [
    { level: 'Easy', q: 'Which tells you people keep finding it useful?', options: ['Signups', 'Retention', 'Page views'], right: 1 },
    { level: 'Medium', q: 'Week-4 retention is 8%. Signups doubled. Is it working?', options: ['Yes', 'Not yet', 'Can’t tell from these'], right: 1 },
    { level: 'Hard', q: 'Which is a leading indicator for a study app?', options: ['Revenue', 'Sessions in week one', 'Downloads'], right: 1 }
  ],
  priority: [
    { level: 'Easy', q: 'High impact, low effort. When?', options: ['First', 'Last', 'Never'], right: 0 },
    { level: 'Medium', q: 'Two features, same impact. One is reversible. Pick…', options: ['The reversible one', 'The bigger one', 'Both'], right: 0 },
    { level: 'Hard', q: 'A loud customer wants X. Nobody else asked. You…', options: ['Build X', 'Ask five others about the problem behind X', 'Ignore it'], right: 1 }
  ]
}
