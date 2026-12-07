import { describe, expect, it } from 'vitest'
import { applyCommand, diagramFigure, emptyBoard, type Diagram } from './adapter'

const MAP: Diagram = {
  component: 'diagram',
  nodes: [{ id: 'this', label: 'Matrix operations' }, { id: 'p0', label: 'Vectors and scalars' }, { id: 'n0', label: 'Linear transformations and their matrices' }, { id: 'n1', label: 'Eigenvalues' }],
  edges: [['p0', 'this', 'needed for'], ['this', 'n0', 'leads to'], ['this', 'n1', 'leads to']],
}

describe('a topic diagram is drawn as a figure, not written as text', () => {
  it('puts what it builds on left, the topic in the middle, what it opens right, joined by arrows', () => {
    const f = diagramFigure('map', 'main', MAP)!
    const at = (id: string) => f.layout.boxes.find((b) => b.id === id)!
    expect(at('p0').x).toBeLessThan(at('this').x)
    expect(at('n0').x).toBeGreaterThan(at('this').x)
    expect(f.layout.links.map((l) => ('from' in l ? `${l.from}>${l.to}` : ''))).toEqual(['p0>this', 'this>n0', 'this>n1'])
    expect(f.layout.boxes.filter((b) => b.type === 'label').map((b) => b.lines[0])).toEqual(['Builds on', 'Opens'])
    expect(f.data.blocks.find((b) => b.id === 'this')).toMatchObject({ type: 'node', variant: 'accent' })
    for (const b of f.layout.boxes) expect(b.lines.length).toBeLessThanOrEqual(3)
  })
  it('lands on the board as a figure', () => {
    const st = applyCommand(emptyBoard(), { command: 'board_draw', id: 'map', slot: 'main', data: MAP } as never)
    expect(st.figures).toHaveLength(1)
    expect(st.writes).toHaveLength(0)
  })
})
