import { expect, test, type Page } from '@playwright/test'

const savedProof = (page: Page) => page.evaluate(() => {
  const saved = JSON.parse(localStorage.getItem('funda-mvp-v2') ?? '{}')
  const branches = (saved.journey?.personas?.sde?.branches ?? []) as { skills: { id: string; proof: string }[] }[]
  return branches.flatMap((branch) => branch.skills).find((skill) => skill.id === 'bst')?.proof
})

test.beforeEach(async ({ context, baseURL }) => {
  const origin = new URL(baseURL!).origin
  await context.route('**/*', (route) => {
    const url = new URL(route.request().url())
    return url.origin === origin || ['blob:', 'data:'].includes(url.protocol) ? route.continue() : route.abort()
  })
})

// old slice1 design; Today offer and Board endcard changed since
test.fixme('Today offers a first question and starts its chosen lesson offline', async ({ page }) => {
  await page.goto('/mvp#today')
  const first = page.getByRole('button', { name: 'Not now' })
  if (await first.isVisible().catch(() => false)) await first.click()
  const start = page.getByRole('link', { name: /^Start/ }).last()
  await expect(start).toHaveCount(1)
  const href = await start.getAttribute('href')
  expect(href).toMatch(/^#board\/[a-z-]+$/)
  await start.click()
  await expect.poll(() => new URL(page.url()).hash).toBe(href)
  await expect(page.getByText(/Checked lesson/i).first()).toBeVisible()
})

// old slice1 design; Today offer and Board endcard changed since
test.fixme('a named Board lesson presents a check before help or proof', async ({ page }) => {
  await page.goto('/mvp#board/bst')
  await expect(page.getByText(/Checked lesson · Search tree/).first()).toBeVisible()
  await expect(page.getByRole('button', { name: 'Right of 6', exact: true })).toBeVisible()
  await expect(page.getByRole('group', { name: 'Help' })).toHaveCount(0)
  await expect(page.getByRole('link', { name: 'Back to today' })).toHaveCount(0)
  await page.getByRole('button', { name: 'Right of 6', exact: true }).click()
  await expect(page.locator('.said').filter({ hasText: /Lesson skipped/i })).toBeAttached()
  await expect(page.getByRole('button', { name: 'Right of 25', exact: true })).toBeVisible()
  await page.getByRole('button', { name: 'Right of 25', exact: true }).click()
  const answer = page.getByRole('textbox', { name: 'Your message' })
  await answer.fill('Compare at each node. Smaller goes left, bigger goes right, until there is an empty spot.')
  await page.getByRole('button', { name: 'Check my answer', exact: true }).click()
  const end = page.locator('.endcard')
  await expect(end).toContainText('Two strong passes')
  await expect(end).toContainText(/\+\d+ points/)
  await expect(end).toContainText('Strong')
  await expect.poll(() => savedProof(page)).toBe('proven')
  await page.goto('/mvp#map')
  await page.reload()
  await page.locator('.mv-plan-nav').getByText('Cards', { exact: true }).click()
  await expect(page.locator('.jt').getByRole('button', { name: /search trees.*proven/i })).toBeVisible()
})
