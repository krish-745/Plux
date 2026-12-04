import { describe, expect, it } from 'vitest'
import { addCourseSet, editCourseSet, moveCourseSet, refusalLines, type ChangeSet } from './courseChanges'

const add = { id: 'CS999', name: 'Demo', semester: '5', credits: '3', courseType: 'DE' as const, ltpc: '3-0-0-3', programmes: 'CS, EE', topics: 'Graphs\nTrees' }
const ok = (r: ChangeSet | string) => r as ChangeSet

describe('course change sets', () => {
  it('add course builds one add_course op with topics', () => {
    const cs = ok(addCourseSet(add))
    expect(cs.graph).toBe('cs')
    expect(cs.ops[0]!.op).toBe('add_course')
    expect(cs.ops[0]!.programmes).toEqual(['CS', 'EE'])
    expect((cs.ops[0]!.topics as unknown[]).length).toBe(2)
    expect(cs.ops[0]!.semester).toBe(5)
  })
  it('add course refuses missing fields', () => {
    expect(typeof addCourseSet({ ...add, ltpc: '' })).toBe('string')
    expect(typeof addCourseSet({ ...add, semester: '9' })).toBe('string')
  })
  it('edit builds credits, material and prerequisite ops', () => {
    const cs = ok(editCourseSet({ courseId: 'CS1', credits: '4', syllabus: 'x', addRequires: [{ skill: 'a', requires: 'b' }], removeRequires: [{ skill: 'c', requires: 'd' }] }))
    expect(cs.ops.map((o) => o.op)).toEqual(['set_course', 'add_material', 'add_requires', 'remove_requires'])
    expect(typeof editCourseSet({ courseId: 'CS1', credits: '', syllabus: '', addRequires: [], removeRequires: [] })).toBe('string')
  })
  it('move sets only the semester', () => {
    expect(ok(moveCourseSet({ courseId: 'CS1', semester: '6' })).ops).toEqual([{ op: 'set_course', id: 'CS1', semester: 6 }])
  })
  it('refusal lines read the 422 detail', () => {
    expect(refusalLines({ message: 'm', errors: [{ op: 0, message: 'bad' }] })).toEqual(['bad'])
    expect(refusalLines('plain')).toEqual(['plain'])
  })
})
