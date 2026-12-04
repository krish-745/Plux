// Course change sets (T253). Run: npm run test:unit
import assert from "node:assert/strict"
import { test } from "node:test"

import { addCourseSet, editCourseSet, moveCourseSet, refusalLines } from "../lib/course-change-set.ts"

const add = { id: "CS999", name: "Demo", semester: "5", credits: "3", courseType: "DE", ltpc: "3-0-0-3", programmes: "CS, EE", topics: "Graphs\nTrees" }

test("add course builds one add_course op with topics", () => {
  const cs = addCourseSet(add)
  assert.equal(cs.graph, "cs")
  assert.equal(cs.ops[0].op, "add_course")
  assert.deepEqual(cs.ops[0].programmes, ["CS", "EE"])
  assert.equal(cs.ops[0].topics.length, 2)
  assert.equal(cs.ops[0].semester, 5)
})
test("add course refuses missing fields", () => {
  assert.equal(typeof addCourseSet({ ...add, ltpc: "" }), "string")
  assert.equal(typeof addCourseSet({ ...add, semester: "9" }), "string")
})
test("edit builds credits, material and prerequisite ops", () => {
  const cs = editCourseSet({ courseId: "CS1", credits: "4", syllabus: "x", addRequires: [{ skill: "a", requires: "b" }], removeRequires: [{ skill: "c", requires: "d" }] })
  assert.deepEqual(cs.ops.map((o) => o.op), ["set_course", "add_material", "add_requires", "remove_requires"])
  assert.equal(typeof editCourseSet({ courseId: "CS1", credits: "", syllabus: "", addRequires: [], removeRequires: [] }), "string")
})
test("move sets only the semester", () => {
  assert.deepEqual(moveCourseSet({ courseId: "CS1", semester: "6" }).ops, [{ op: "set_course", id: "CS1", semester: 6 }])
})
test("refusal lines read the 422 detail", () => {
  assert.deepEqual(refusalLines({ message: "m", errors: [{ op: 0, message: "bad" }] }), ["bad"])
  assert.deepEqual(refusalLines("plain"), ["plain"])
})
