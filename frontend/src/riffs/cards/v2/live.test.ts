import { describe, expect, it } from 'vitest'
import { leadCard, ownCards, type RawModelTopic } from './live'

const T: RawModelTopic[] = [
  { topic: 'deque', name: 'Double-ended queue', state: 'practising' },
  { topic: 'graphs', name: 'Graphs', state: 'proven', for_goal: true },
  { topic: 'outside_customer_interviews', name: 'Customer interviews', state: 'not_started', outside: true, for_goal: true },
  { topic: 'bfs', name: 'Breadth-first search', state: 'review_due', for_goal: true },
]

describe('Cards v2 live: the student\'s own cards from /model', () => {
  it('orders goal cards, then outside the syllabus, then the rest', () => {
    expect(ownCards(T).map((c) => [c.id, c.group])).toEqual([
      ['graphs', 'goal'], ['bfs', 'goal'], ['outside_customer_interviews', 'outside'], ['deque', 'other'],
    ])
  })

  it('finds a card face by name, so outside cards keep their art', () => {
    const out = ownCards(T).find((c) => c.group === 'outside')!
    expect(out.card).toMatchObject({ id: 'customer_interviews', art: true })
    expect(out.proof).toBe('new')
  })

  it('maps proof states to the card rungs and draws a card for a topic with no art', () => {
    const by = Object.fromEntries(ownCards(T).map((c) => [c.id, c]))
    expect(by.graphs!.proof).toBe('proven')
    expect(by.bfs!.proof).toBe('shaky')
    expect(by.deque!.card).toMatchObject({ name: 'Double-ended queue', art: false })
  })

  it('uses the skill card a topic feeds when the model names one', () => {
    expect(ownCards([{ topic: 'bfs', name: 'Breadth-first search', state: 'proven', card: 'graphs' }])[0]!.card).toMatchObject({ id: 'graphs', art: true })
  })

  it('leads with the first goal card still to prove; nothing when the model is empty', () => {
    expect(leadCard(ownCards(T))?.id).toBe('bfs')
    expect(leadCard(ownCards(undefined))).toBeUndefined()
  })
})

describe('Cards v2 live: one collectible per skill card', () => {
  it('folds the topics that feed a card into it, best rung wins; a topic with no card is listed, not drawn', async () => {
    const { setCards } = await import('./live')
    const { cards, loose } = setCards([
      { topic: 'matrix_ops', name: 'Matrix operations', state: 'proven', card: 'linear_algebra', for_goal: true },
      { topic: 'eigen', name: 'Eigenvalues', state: 'not_started', card: 'linear_algebra' },
      { topic: 'demand', name: 'Demand curve', state: 'not_started', card: null },
    ])
    expect(cards.map((c) => [c.id, c.proof, c.group, c.topics.length])).toEqual([['linear_algebra', 'proven', 'goal', 2]])
    expect(cards[0]!.detail.moves).toEqual(['Matrix operations', 'Eigenvalues'])
    expect(cards[0]!.detail.foot[1]).toEqual(['Proven', '1 of 2'])
    expect(loose.map((c) => c.id)).toEqual(['demand'])
  })
})
