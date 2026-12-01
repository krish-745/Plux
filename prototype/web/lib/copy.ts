// Student-facing strings for the B3 surfaces, in one place so the /humanizer pass touches one file.
// Strings that depend on the engine's numbers (strength words, "2 of 3 checks toward Proven", the flag message)
// come from the API (prototype/api/strength.py, flags.py) and are never written here.

export const COPY = {
  feedback: {
    ask: "Was this change right?",
    yes: "Yes",
    notThis: "Not this",
    thanksYes: "Thanks. We'll keep going like this.",
    thanksNotThis: "Thanks. We've noted that this one wasn't right.",
    reasonLabel: "Anything to add? (optional)",
    send: "Send",
    failed: "That didn't save. Try again.",
  },
  why: {
    open: "Why this?",
  },
  strength: {
    label: "How well it's holding",
  },
  ready: {
    start: "Start",
    inWeek: "In your week",
  },
  flag: {
    held: "Not counted for now",
    heldNote: "You flagged this one, so it isn't counted yet.",
  },
}
