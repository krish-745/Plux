/**
 * Zod/pydantic parity: the server's shared fixtures (prototype/api/board/gen/fixtures/) must get the same verdict
 * here as in pydantic (board/gen/tests/test_fixtures.py). Valid ones parse; invalid ones fail, and a fixture that
 * names a model rule (R1..R11) fails with that rule. BOARD_FIXTURES points elsewhere when the backend isn't merged in.
 */
import { existsSync, readFileSync } from 'node:fs'
import { resolve } from 'node:path'
import { describe, expect, it } from 'vitest'
import { Compose } from './blocks'
import { DraftCommand } from './commands'

const dir = [process.env.BOARD_FIXTURES, resolve(__dirname, '../../../../backend/prototype/api/board/gen/fixtures')].find((d) => d && existsSync(resolve(d, 'compose.valid.json')))
interface Fixture { name: string; value: unknown; rule?: string }
const load = (f: string): Fixture[] => JSON.parse(readFileSync(resolve(dir!, `${f}.json`), 'utf8'))

describe.skipIf(!dir)('Zod agrees with pydantic on the shared fixtures', () => {
  for (const [file, schema] of [['compose', Compose], ['commands', DraftCommand]] as const) {
    for (const f of dir ? load(`${file}.valid`) : []) {
      it(`${file} valid: ${f.name}`, () => {
        const r = schema.safeParse(f.value)
        expect(r.success, r.success ? '' : JSON.stringify(r.error.issues.slice(0, 2))).toBe(true)
      })
    }
    for (const f of dir ? load(`${file}.invalid`) : []) {
      it(`${file} invalid (${f.rule}): ${f.name}`, () => {
        const r = schema.safeParse(f.value)
        expect(r.success).toBe(false)
        if (!r.success && f.rule && f.rule !== 'schema') expect(r.error.issues.map((i) => i.message).join(' | ')).toMatch(new RegExp(`^${f.rule}:|\\| ${f.rule}:`))
      })
    }
  }
})
