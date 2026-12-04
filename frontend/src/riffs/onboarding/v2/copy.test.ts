import { execFileSync } from 'node:child_process'
import { mkdtempSync, writeFileSync } from 'node:fs'
import { tmpdir } from 'node:os'
import { join, resolve } from 'node:path'
import { describe, expect, it } from 'vitest'
import { DECK, t } from './copy'

describe('riff v2 copy', () => {
  it('passes the copy lint (copy-voice, COPY-03)', () => {
    const dir = mkdtempSync(join(tmpdir(), 'v2-copy-'))
    const deck = join(dir, 'deck.jsonl')
    writeFileSync(deck, Object.entries(DECK).map(([id, s]) => JSON.stringify({ id, moment: s.moment, text: s.text, ...('fixed' in s ? { fixed: s.fixed } : {}) })).join('\n'))
    const lint = resolve(__dirname, '../../../../../scripts/copy-lint.py')
    let out = ''
    try {
      out = execFileSync('python3', [lint, deck], { encoding: 'utf8' })
    } catch (e) {
      out = String((e as { stdout?: string }).stdout ?? e)
      throw new Error(out)
    }
    expect(out).toMatch(/ 0 errors/)
  })

  it('fills slots and leaves a missing one visible', () => {
    expect(t('passDrop', { name: 'Asha' })).toBe('Nice to meet you, Asha. I’m an AI, and that’s your pass. It fills in as we talk.')
    expect(t('checkWhere', { subject: 'Algorithms' })).toContain('{at}')
  })

  it('says Plux is an AI in onboarding, after the name, not in the hello (PLX-01)', () => {
    expect(DECK.hello.text).not.toMatch(/AI/)
    expect(DECK.passDrop.text).toMatch(/an AI/)
  })
})
