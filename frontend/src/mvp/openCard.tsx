/**
 * Opening a card (C2). Callers only ever call `openSkillCard(element, skill)`; the holo thread (src/mvp/holo/) owns how
 * the card flies out, tilts in the light and turns over to its back (CardBack).
 */
import type { Skill } from '@/base/journey'
import { openSkill } from './holo/skill'

export function openSkillCard(el: Element, skill: Skill) {
  openSkill(el.closest('button, a, [tabindex]') ?? el, skill)
}
