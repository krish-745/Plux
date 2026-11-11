<script setup lang="ts">
/** The journey as branches off one line. Grow one, set one aside or cut one, and it tells you what that costs before anything moves. */
import { ref } from 'vue'
import Icon from './Icon.vue'
import SkillCard from './SkillCard.vue'
import { PROOF_WORD, activeBranches, canExtend, extend, impactOf, maths, points, restore, shelfOf, shelve, shelved, skillsOf, type Branch, type Impact, type Shelf, type Skill } from './journey'
import type { MoodId } from './moods'
import { feel } from './theme'

type Ask = { b: Branch; act: Shelf | 'restore'; impact: Impact }
const ask = ref<Ask | null>(null)
const sel = ref<Skill | null>(null)
const short = ref('')

const MOOD: Record<Skill['proof'], MoodId> = { proven: 'proven', practising: 'listening', fading: 'notYet', new: 'notStarted', claimed: 'sheepish' }
function open(s: Skill, e: Event) {
  ask.value = null
  short.value = ''
  sel.value = sel.value?.id === s.id ? null : s
  feel(MOOD[s.proof], e.currentTarget as Element)
}
function propose(b: Branch, act: Shelf | 'restore') {
  sel.value = null
  short.value = ''
  ask.value = { b, act, impact: impactOf(b, act) }
  feel('replan')
}
function confirm() {
  const a = ask.value
  if (!a) return
  if (a.act === 'restore') restore(a.b)
  else if (a.impact.ok) shelve(a.b, a.act)
  else return propose(a.b, 'archived')
  ask.value = null
  feel(a.act === 'restore' ? 'right' : 'saved')
}
function grow(b: Branch, e: Event) {
  ask.value = null
  sel.value = null
  const need = (b.more.price ?? 0) - points.value
  if (extend(b)) {
    short.value = ''
    feel('right', e.currentTarget as Element)
  } else {
    short.value = `${b.more.t} needs ${need} more points. Passing a check on a core skill gets you there fastest.`
    feel('almost', e.currentTarget as Element)
  }
}
const SHELF_WORD: Record<Shelf, string> = { archived: 'Archived', pruned: 'Cut' }
</script>

<template>
  <div class="jt">
    <TransitionGroup tag="div" name="jt-row" class="jt-rows">
      <section v-for="b in activeBranches" :key="b.id" class="jt-branch">
        <header class="jt-head">
          <h2>{{ b.t }}</h2>
          <small>{{ b.why }}</small>
          <span class="jt-acts">
            <button class="jt-act" @click="propose(b, 'archived')">Archive</button>
            <button class="jt-act" @click="propose(b, 'pruned')">Cut</button>
          </span>
        </header>
        <TransitionGroup tag="ol" name="jt-card" class="jt-cards">
          <li v-for="s in skillsOf(b)" :key="s.id">
            <button class="sc-slot" :class="{ picked: sel?.id === s.id }" :aria-label="`${s.t}: ${PROOF_WORD[s.proof]}`" @click="open(s, $event)"><SkillCard :skill="s" /></button>
          </li>
          <li v-if="canExtend(b)" key="grow">
            <button class="jt-grow" :aria-label="`Add ${b.more.t} for ${b.more.price} points`" @click="grow(b, $event)">
              <Icon name="plus" bold :size="20" />
              <b>{{ b.more.t }}</b>
              <small><Icon name="bolt" bold :size="12" />{{ b.more.price }}</small>
            </button>
          </li>
        </TransitionGroup>
      </section>
    </TransitionGroup>

    <section v-if="shelved.length" class="jt-shelf" aria-label="Set aside">
      <button v-for="b in shelved" :key="b.id" class="chip" @click="propose(b, 'restore')"><Icon name="undo" :size="15" />{{ b.t }}<small>{{ SHELF_WORD[shelfOf(b)!] }}</small></button>
    </section>

    <Transition name="swap-text" mode="out-in">
      <aside v-if="ask" :key="`${ask.b.id}${ask.act}`" class="diff jt-bar">
        <div><b>{{ ask.impact.title }}</b><small>{{ ask.impact.line }}</small></div>
        <button class="pill small ghost-d" @click="ask = null">Keep it</button>
        <button class="pill small dark" @click="confirm">{{ ask.impact.cta }}</button>
      </aside>
      <aside v-else-if="sel" :key="sel.id" class="diff jt-bar">
        <div><b>{{ sel.t }}: {{ PROOF_WORD[sel.proof] }}</b><small>{{ sel.ev }}. {{ maths(sel) }} a check<template v-if="sel.courses.length">. Earned through {{ sel.courses.map((c) => `${c.code} ${c.t}`).join(', ') }}</template>.</small></div>
        <a href="#board" class="pill small dark">{{ sel.proof === 'fading' ? 'Review' : sel.proof === 'new' ? 'Start' : 'Practise' }}</a>
      </aside>
      <aside v-else-if="short" key="short" class="diff jt-bar"><div><b>Not enough points yet</b><small>{{ short }}</small></div></aside>
    </Transition>
  </div>
</template>
