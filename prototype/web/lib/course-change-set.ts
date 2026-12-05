// Builds the change set the course-changes API takes (prototype/api/course_changes.py). Pure: no fetch, no state.

/** The main course graph (prototype/api/course_change_examples use "cs"). */
export const COURSE_GRAPH = "cs"

export type CourseType = "Core" | "DE" | "IDE"
export type Mode = "add" | "edit" | "move"

export type AddForm = {
  id: string
  name: string
  semester: string
  credits: string
  courseType: CourseType
  ltpc: string
  programmes: string
  topics: string
}
export type EditForm = {
  courseId: string
  credits: string
  syllabus: string
  addRequires: { skill: string; requires: string }[]
  removeRequires: { skill: string; requires: string }[]
}
export type MoveForm = { courseId: string; semester: string }

export type Op = Record<string, unknown>
export type ChangeSet = { graph: string; title: string; ops: Op[] }

const list = (s: string, sep: RegExp) => s.split(sep).map((x) => x.trim()).filter(Boolean)
export const slug = (s: string) => s.toLowerCase().replace(/[^a-z0-9]+/g, "_").replace(/^_+|_+$/g, "")

export function addCourseSet(f: AddForm): ChangeSet | string {
  const id = f.id.trim()
  if (!id) return "Give the course a code."
  if (!f.name.trim()) return "Give the course a name."
  const semester = Number(f.semester)
  if (!Number.isInteger(semester) || semester < 1 || semester > 8) return "Semester is a whole number from 1 to 8."
  const credits = Number(f.credits)
  if (f.credits.trim() === "" || !(credits > 0)) return "Credits must be more than 0."
  if (!f.ltpc.trim()) return "Give the hours as L-T-P-C, like 3-0-0-3."
  const used = new Set<string>()
  const topics = list(f.topics, /\n/).map((line) => {
    let tid = `${slug(id)}_${slug(line)}`
    while (used.has(tid)) tid += "_2"
    used.add(tid)
    return { id: tid, name: line, skills: [{ id: tid, name: line }] }
  })
  return {
    graph: COURSE_GRAPH,
    title: `New course ${id}: ${f.name.trim()}`,
    ops: [{ op: "add_course", id, name: f.name.trim(), semester, credits, course_type: f.courseType, ltpc: f.ltpc.trim(), programmes: list(f.programmes, /[,\n]/), topics }],
  }
}

export function editCourseSet(f: EditForm): ChangeSet | string {
  const id = f.courseId.trim()
  if (!id) return "Pick a course."
  const ops: Op[] = []
  if (f.credits.trim() !== "") {
    const credits = Number(f.credits)
    if (!(credits > 0)) return "Credits must be more than 0."
    ops.push({ op: "set_course", id, credits })
  }
  if (f.syllabus.trim()) ops.push({ op: "add_material", course_id: id, title: `Syllabus for ${id}`, text: f.syllabus.trim() })
  for (const r of f.addRequires) if (r.skill.trim() && r.requires.trim()) ops.push({ op: "add_requires", skill: r.skill.trim(), requires: r.requires.trim() })
  for (const r of f.removeRequires) if (r.skill.trim() && r.requires.trim()) ops.push({ op: "remove_requires", skill: r.skill.trim(), requires: r.requires.trim() })
  if (!ops.length) return "Change at least one thing."
  return { graph: COURSE_GRAPH, title: `Edit course ${id}`, ops }
}

export function moveCourseSet(f: MoveForm): ChangeSet | string {
  const id = f.courseId.trim()
  if (!id) return "Pick a course."
  const semester = Number(f.semester)
  if (!Number.isInteger(semester) || semester < 1 || semester > 8) return "Semester is a whole number from 1 to 8."
  return { graph: COURSE_GRAPH, title: `Move ${id} to semester ${semester}`, ops: [{ op: "set_course", id, semester }] }
}

/** 422 detail from the API: {message, errors:[{op,message}]}. */
export function refusalLines(detail: unknown): string[] {
  const d = detail as { message?: string; errors?: { op?: unknown; message: string }[] } | null
  if (d && Array.isArray(d.errors) && d.errors.length) return d.errors.map((e) => e.message)
  return [typeof detail === "string" ? detail : d?.message ?? "The change was refused."]
}
