<script setup lang="ts">
import { computed, nextTick, onBeforeUnmount, onMounted, ref, watch } from 'vue'
import Count from './Count.vue'
import Logo from './Logo.vue'
import TabBar from './TabBar.vue'
import Guide from './Guide.vue'
import Icon from './Icon.vue'
import type { MoodId } from './moods'
import { multiplier, nextMultiplier, persona, points, streak } from './journey'
import { asked, cue } from './theme'

const props = defineProps<{ screen: string }>()

const WEEK = ['M', 'T', 'W', 'T', 'F', 'S', 'S']
const CHIPS = computed(() => persona.value.chips)

const guide = ref<InstanceType<typeof Guide> | null>(null)
const input = ref<HTMLInputElement | null>(null)
const open = ref(false)
const listening = ref(false)
const draft = ref('')

watch(cue, (c) => {
  if (c.look) guide.value?.lookAt(c.look, 1.2)
  if (c.beat) guide.value?.react(c.beat as 'hop')
  if (c.mood) guide.value?.feel(c.mood)
  if (c.rest !== undefined) {
    screenMood = c.rest
    if (!asleep) guide.value?.settle(c.rest)
  }
})

watch(asked, (a) => {
  reveal()
  if (a.draft) draft.value = a.draft
  listening.value = !!a.talk
})

/* Left alone for a while it nods off, and any movement wakes it. */
let screenMood: MoodId | null = null
let asleep = false
let dozeTimer = 0
function awake() {
  if (asleep) {
    asleep = false
    guide.value?.settle(screenMood)
    guide.value?.react('perk')
  }
  clearTimeout(dozeTimer)
  dozeTimer = window.setTimeout(() => {
    if (open.value) return
    asleep = true
    guide.value?.settle('dozing')
  }, 45000)
}

const feel_ = (m: MoodId) => guide.value?.feel(m)

function reveal() {
  if (!open.value) guide.value?.feel('listening', 2400)
  open.value = true
  nextTick(() => {
    guide.value?.lookAt(input.value, 1.6)
    input.value?.focus()
  })
}
function conceal() {
  input.value?.blur()
  listening.value = false
  open.value = false
}
function toggle() {
  if (open.value) conceal()
  else reveal()
}
/* A click anywhere else closes it, unless something is half typed. */
function away(e: PointerEvent) {
  if (!open.value || draft.value.trim() || listening.value) return
  const t = e.target as Element
  if (!t.closest('.navp, .mascot')) conceal()
}
function go() {
  if (!draft.value.trim()) return
  location.hash = 'board'
}
function chip(c: string) {
  guide.value?.react('nod')
  draft.value = c
  input.value?.focus()
}
function onKey(e: KeyboardEvent) {
  const field = ['INPUT', 'TEXTAREA'].includes((e.target as HTMLElement).tagName)
  if (e.key === '/' && !field) {
    e.preventDefault()
    reveal()
  } else if (e.key === 'v' && !field) {
    reveal()
    listening.value = !listening.value
  } else if (e.key === 'Escape') {
    conceal()
  }
}
onMounted(() => {
  window.addEventListener('keydown', onKey)
  window.addEventListener('pointerdown', away)
  window.addEventListener('pointermove', awake, { passive: true })
  window.addEventListener('keydown', awake)
  awake()
})
onBeforeUnmount(() => {
  window.removeEventListener('keydown', onKey)
  window.removeEventListener('pointerdown', away)
  window.removeEventListener('pointermove', awake)
  window.removeEventListener('keydown', awake)
  clearTimeout(dozeTimer)
})
</script>

<template>
  <header class="top" :class="{ 'no-m': screen === 'today' }">
    <a href="#today" class="mark" aria-label="Funda home"><Logo :height="26" /></a>
    <div class="meters">
      <span class="m-flame" tabindex="0" @pointerenter="feel_('proven')"><Icon name="flame" bold :size="18" /><Count :value="streak" />
        <span class="m-pop"><b>{{ streak }} days in a row</b><small class="m-x">Every check counts ×{{ multiplier }}<template v-if="nextMultiplier">, ×{{ nextMultiplier.x }} at {{ nextMultiplier.days }} days</template></small><span class="m-week"><i v-for="(d, i) in WEEK" :key="i" :class="{ on: i < streak }" :style="{ '--i': i }">{{ d }}</i></span></span>
      </span>
      <span title="Points to spend on deeper chapters" @pointerenter="feel_('right')"><Icon name="bolt" bold :size="18" /><Count :value="String(points)" /></span>
    </div>
  </header>

  <button class="mascot" :class="{ centre: screen === 'today' }" aria-label="Ask your professor" @click="toggle">
    <Guide ref="guide" :size="132" tone="Moon" :wake-glyph="screen === 'today' ? 5.5 : 8.5" />
  </button>

  <!-- After Nexus Loop's veil: a bloom anchored at the bottom centre that rises over the whole page, a band of the palette riding its edge, a little chalk dust going up with it. -->
  <div class="veil" :class="{ open }" aria-hidden="true">
    <i class="veil-pool" />
    <i class="veil-tint" />
    <div class="veil-rise"><i class="veil-crest" /><i class="veil-dust" /></div>
    <i class="veil-page" />
  </div>

  <div class="navp" :class="{ open, listening }">
    <div class="navp-chips" :inert="!open"><button v-for="(c, i) in CHIPS" :key="c" type="button" :style="{ '--i': i }" @click="chip(c)">{{ c }}</button></div>
    <!-- One capsule the whole way: the tabs spread and blur out as it widens, and the prompt resolves in the same shape. -->
    <form class="dock navp-bar" :class="{ open }" :style="{ '--mic-r': `${draft ? 77 : 29}px` }" aria-label="Ask your professor" @submit.prevent="go">
      <TabBar :screen="screen" :inert="open" />
      <div class="field" :inert="!open"><input ref="input" v-model="draft" placeholder="What do you need help with?" aria-label="Your question" /></div>
      <button type="button" class="tool" style="--i: 0" aria-label="Add a file" data-tip="Add a file" :tabindex="open ? 0 : -1"><Icon name="plus" bold :size="26" /></button>
      <button type="button" class="tool" style="--i: 1" aria-label="Add a photo" data-tip="Photo" :tabindex="open ? 0 : -1"><Icon name="snap" bold :size="26" /></button>
      <button type="button" class="tool" style="--i: 2" aria-label="Close" data-tip="Close" :tabindex="open ? 0 : -1" @click="conceal"><Icon name="close" bold :size="26" /></button>
      <button type="button" class="tool" style="--i: 3" aria-label="Talk" data-tip="Talk" :tabindex="open ? 0 : -1" @click="listening = !listening"><Icon name="mic" bold :size="26" /></button>
      <span class="end" :class="{ on: open && draft }"><button class="round send" :class="{ off: !draft }" aria-label="Send" :tabindex="open && draft ? 0 : -1"><Icon name="send" :size="20" /></button></span>
      <button type="button" class="listen" :class="{ on: listening }" aria-label="Stop listening" :tabindex="listening ? 0 : -1" @click="listening = false"><span>Listening</span></button>
    </form>
  </div>
</template>
