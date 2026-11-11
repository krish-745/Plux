<script setup lang="ts">
/**
 * Home: the professor in the middle with the one thing to do next, and a place to talk to it right underneath.
 * What's coming sits on its left, the cards you're collecting on its right, and it reacts to whichever you touch.
 */
import { computed, onBeforeUnmount, onMounted, ref } from 'vue'
import CardStack from './CardStack.vue'
import Face from './Face.vue'
import Icon from './Icon.vue'
import SkillCard from './SkillCard.vue'
import Stream from './Stream.vue'
import SwapText from './SwapText.vue'
import Tabs from './Tabs.vue'
import { activeSkills, nextUnlock, multiplier, persona, points, proven, readiness, toGo, type Skill } from './journey'
import type { MoodId } from './moods'
import { vReveal } from './reveal'
import { askProfessor, feel, rest } from './theme'

const picked = ref('bus')
const now = computed(() => persona.value.steps.find((t) => t.id === picked.value)!)
const options = computed(() => persona.value.steps.map(({ id, label }) => ({ id, label })))
const aside = ref('')
const said = computed(() => aside.value || now.value.why)

/* The pile leads with what wants attention: fading first, then what you're working on, then what you've earned. */
const ORDER: Record<Skill['proof'], number> = { fading: 0, practising: 1, proven: 2, claimed: 3, new: 4 }
const DECK = computed(() => [...activeSkills.value].sort((a, b) => ORDER[a.proof] - ORDER[b.proof]).slice(0, 5))

function pick(id: string) {
  picked.value = id
  rest(now.value.mood)
}
function touch(say: string, mood: MoodId, e: Event) {
  aside.value = say
  feel(mood, e.currentTarget as Element)
}
function untouch() {
  aside.value = ''
}

let hello = 0
onMounted(() => {
  rest(now.value.mood)
  hello = window.setTimeout(() => feel('note'), 1400)
})
onBeforeUnmount(() => {
  clearTimeout(hello)
  rest(null)
})
</script>

<template>
  <main class="home">
    <section class="h-side h-later" aria-label="Coming up">
      <h2>Coming up</h2>
      <a v-for="r in persona.later" :key="r.id" class="row-card" :href="`#${r.href}`" @pointerenter="touch(r.say, r.mood, $event)" @pointerleave="untouch" @focus="touch(r.say, r.mood, $event)" @blur="untouch">
        <span class="row-face"><Face :mood="r.mood" :size="44" /></span>
        <span class="row-copy"><b>{{ r.t }}</b><small>{{ r.s }}</small></span>
        <Icon name="chev" :size="18" class="row-go" />
      </a>
    </section>

    <section class="h-centre">
      <div :key="now.id" v-reveal class="h-say t-stagger">
        <h1 class="t-stagger-line t-stagger-line--1">{{ now.title }}</h1>
      </div>
      <p class="h-words"><Stream :key="said" :text="said" /></p>
      <Tabs label="How long have you got?" :options="options" :model-value="picked" quiet @update:model-value="pick" />
      <a href="#board" class="pill accent go t-learn" @pointerenter="feel('right')">
        <SwapText :text="now.cta" />
        <span class="t-learn-chevron"><svg width="22" height="22" viewBox="0 0 16 16" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="round" aria-hidden="true"><path class="t-learn-arm t-learn-arm-top" d="M6 4L10 8" /><path class="t-learn-arm t-learn-arm-bot" d="M10 8L6 12" /></svg></span>
      </a>

      <div class="h-ask">
        <div class="h-bar">
          <button class="h-field" @click="askProfessor()" @pointerenter="feel('listening')">
            <span>Ask me anything, or show me a problem</span>
            <kbd>/</kbd>
          </button>
          <button class="h-tool" aria-label="Snap a photo" data-tip="Snap the board" @click="askProfessor()"><Icon name="snap" bold :size="22" /></button>
          <button class="h-tool talk" aria-label="Talk to your professor" data-tip="Just talk" @click="askProfessor({ talk: true })" @pointerenter="feel('listening')"><Icon name="mic" bold :size="22" /></button>
        </div>
        <div class="h-chips"><button v-for="c in persona.chips" :key="c" @click="askProfessor({ draft: c })">{{ c }}</button></div>
      </div>
    </section>

    <section class="h-side h-cards" aria-label="Your cards">
      <h2>Your cards <small>{{ proven }} proven</small></h2>
      <CardStack :cards="DECK" :scale="1">
        <template #face="{ card, big }"><SkillCard :skill="card" :big="big" /></template>
      </CardStack>

      <a class="row-card h-goal" href="#map">
        <svg class="h-ring" viewBox="0 0 44 44" aria-hidden="true"><circle cx="22" cy="22" r="18" /><circle class="v" pathLength="1" cx="22" cy="22" r="18" :style="{ strokeDasharray: `${readiness / 100} 1` }" /></svg>
        <span class="row-copy"><b>{{ persona.goal }}, {{ readiness }}%</b><small>{{ toGo }} skills to go</small></span>
        <Icon name="chev" :size="18" class="row-go" />
      </a>
      <a v-if="nextUnlock" class="row-card h-power" href="#map">
        <span class="h-bolt"><Icon name="bolt" bold :size="20" /></span>
        <span class="row-copy"><b>{{ points }} to spend<i>×{{ multiplier }} streak</i></b><small v-if="points >= (nextUnlock.price ?? 0)">You can open {{ nextUnlock.t }} now</small><small v-else>{{ (nextUnlock.price ?? 0) - points }} more to open {{ nextUnlock.t }}</small></span>
        <Icon name="chev" :size="18" class="row-go" />
      </a>
    </section>
  </main>
</template>
