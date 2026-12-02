// Student-facing strings for the LLM v2 tool surfaces: the check screen, the forget card, show_cards' cards and map,
// the lesson screen and the modality card. FIRST DRAFTS: every line here waits for a copy pass
// (prototype/api/v2tools/COPY_TODO.md), the same way docs/drafts/engine-copy.md was done.

export const TOOL_COPY = {
  check: {
    loading: "Getting your check ready…",
    kind: {
      placement: "Where you stand",
      prove_it: "Prove it",
      review: "Quick review",
      test_out: "Test out",
    } as Record<string, string>,
    intro: (n: number, topic: string) =>
      n === 1
        ? `1 question on ${topic}. Answer it and I'll show you how you did right after.`
        : `${n} questions on ${topic}. Answer them in one go. I'll show you how you did at the end.`,
    start: "Start",
    of: (i: number, n: number) => `Question ${i} of ${n}`,
    next: "Next",
    skip: "Skip",
    back: "Back",
    finish: (done: number, n: number) => `Finish (${done} of ${n} answered)`,
    grading: "Checking your answers…",
    score: (right: number, of: number) =>
      of === 1 ? (right === 1 ? "Got it right." : "Not this one.") : right === of ? `All ${of} right.` : `${right} of ${of} right.`,
    counted: (n: number) => (n === 0 ? "I couldn't mark this check, so nothing changed." : "I've updated your progress."),
    unmarked: "Couldn't be marked",
    answer: "Answer",
    solution: "How it works",
    done: "Back to today",
    answeredAlready: "You've already answered this check.",
    empty: "I don't have any questions for this check.",
  },
  forget: {
    title: "Forget this?",
    yes: "Forget it",
    no: "Keep it",
    working: "Forgetting…",
    done: "Removed from every chat, summary, and plan.",
    kept: "Kept.",
    gone: "That's already gone.",
    failed: "That didn't work. Try again.",
  },
  cards: {
    title: "Your cards",
    practise: "Practise",
  },
  map: {
    title: (name: string) => `Around ${name}`,
    before: "Feeds this one",
    after: "Leans on this one",
    none: "Nothing here",
    step2: "2 steps away",
    more: (n: number) => `and ${n} more`,
    hedge: "These links come from the syllabus. No one has checked them yet.",
  },
  lesson: {
    card: "Lesson",
    open: "Open the lesson",
    level: { beginner: "Beginner", intermediate: "Intermediate", advanced: "Advanced" } as Record<string, string>,
    goal: "By the end",
    steps: "Steps",
    check: "To finish",
    notBuilt: "This board lesson isn't ready yet. I'll walk you through it in chat for now.",
    askInChat: "Teach me in chat",
    lost: "This lesson isn't open any more. Ask me in chat to open it again.",
    backToday: "Back to today",
  },
  modality: {
    card: "A way to prove it",
    minutes: (m: number) => `About ${m} min`,
    focus: "What it covers",
    rubric: "What counts",
    start: "Start",
    notBuilt: "This one isn't ready yet.",
    instead: "Do a quick check instead",
    insteadAsk: "Can I do a quick check on this instead?",
  },
  proof: {
    Proven: "Proven",
    Shaky: "Shaky",
    "In progress": "In progress",
    "Not started": "Not started",
  } as Record<string, string>,
}
