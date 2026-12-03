// Every word the source chips and the past-papers panel show, in one place.
export const SOURCE_COPY = {
  notRecorded: "Source not recorded",
  notRecordedNote: "We couldn't trace where this came from, so we don't guess.",
  from: "From",
  read: "Read:",
  detailsTitle: "Where this comes from",
  open: "Open source",
  opensNewTab: "opens in a new tab",
  pages: "Pages",
  licence: "Licence",
  course: "Course",
  derivedNote: "Made from the notes below by a model. A person hasn't checked it.",
  madeFrom: "Made from",
  close: "Close",
  pastPapers: "Past papers on this topic",
  hidePastPapers: "Hide past papers",
  pastPapersLoading: "Finding past papers…",
  pastPapersNone: "No past papers on file for this topic yet.",
  pastPapersIntro: "Real questions from earlier exams. Try one without the plan's help.",
} as const

export const KIND_WORDS: Record<string, string> = {
  pyq: "Past paper",
  tutorial: "Tutorial",
  assignment: "Assignment",
  derived: "Made from notes",
  note: "Notes",
  resource: "Course",
}
