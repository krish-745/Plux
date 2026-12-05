import { afterEach, describe, expect, it } from 'vitest'
import { isNotebookLocked, lockNotebook, notebookLockReason, resetNotebookLock, unlockNotebook } from './notebook-lock'

afterEach(resetNotebookLock)

describe('notebook lock (NB-06)', () => {
  it('is open until a check starts, and open again when it ends', () => {
    expect(isNotebookLocked()).toBe(false)
    lockNotebook('mock')
    expect(isNotebookLocked()).toBe(true)
    expect(notebookLockReason()).toBe('mock')
    unlockNotebook()
    expect(isNotebookLocked()).toBe(false)
  })
  it('stays closed until every check has ended', () => {
    lockNotebook('rapid-fire')
    lockNotebook('check')
    unlockNotebook()
    expect(isNotebookLocked()).toBe(true)
    unlockNotebook()
    expect(isNotebookLocked()).toBe(false)
  })
  it('an extra unlock never goes below open', () => {
    unlockNotebook()
    lockNotebook('check')
    expect(isNotebookLocked()).toBe(true)
  })
})
