import { describe, expect, it } from 'vitest'
import { boardWidth, offRest, onBall } from './sphere'

/* Plux turns as a ball: the face rides the surface, the cap is a rigid square board. */
describe('the ball', () => {
  it('leaves the face where it is at rest', () => {
    const m = onBall(20, 50, 0)
    expect(m.x).toBeCloseTo(20)
    expect(m.squeeze).toBeCloseTo(1)
    expect(m.front).toBe(true)
  })
  it('slides the face centre by r·sin θ and squeezes it by cos θ', () => {
    const m = onBall(0, 50, Math.PI / 3)
    expect(m.x).toBeCloseTo(-50 * Math.sin(Math.PI / 3))
    expect(m.squeeze).toBeCloseTo(0.5)
  })
  it('hides the face round the back', () => expect(onBall(0, 50, Math.PI).front).toBe(false))
  it('turns the board rigidly: narrowest at 45°, whole again at 90°', () => {
    expect(boardWidth(0)).toBeCloseTo(1)
    expect(boardWidth(Math.PI / 4)).toBeCloseTo(Math.SQRT1_2)
    expect(boardWidth(Math.PI / 2)).toBeCloseTo(1)
  })
  it('measures the turn from facing front', () => {
    expect(offRest(4 * Math.PI)).toBeCloseTo(0)
    expect(offRest(-Math.PI / 2)).toBeCloseTo(Math.PI / 2)
  })
})
