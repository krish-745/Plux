<script setup lang="ts">
/** You: your own professor, and everything it knows about you. */
import { computed, ref, watchEffect } from 'vue'
import Guide from './Guide.vue'
import TiltCard from './TiltCard.vue'
import Icon from './Icon.vue'
import { PROOF_WORD, activeSkills, persona, personaId } from './journey'
import { vReveal } from './reveal'
import { COLOURS, accentId, setAccent } from './theme'

const KNOWS = ref<{ k: string; v: string; i: string; c: string }[]>([])
watchEffect(() => {
  const sde = personaId.value === 'sde'
  KNOWS.value = [
    { k: 'Goal', v: persona.value.aim, i: 'flag', c: 'blue' },
    { k: 'Why', v: sde ? '“I want to build the thing, not support it.”' : '“I want to find out if people actually want this.”', i: 'spark', c: 'lav' },
    { k: 'Best time', v: 'After class, around 20 minutes', i: 'clock', c: 'pis' },
    { k: 'Watch out for', v: sde ? 'Turns left too early in tree problems' : 'Asks questions that lead the witness', i: 'map', c: 'mar' }
  ]
})
const BAR = { proven: 0.92, fading: 0.55, practising: 0.42, claimed: 0.12, new: 0 }
const PROOF = computed(() => activeSkills.value.filter((s) => s.proof !== 'new').slice(0, 5).map((s) => ({ t: s.t, s: PROOF_WORD[s.proof], v: BAR[s.proof] })))
const guide = ref<InstanceType<typeof Guide> | null>(null)
const editing = ref('')
const draft = ref('')

function edit(k: string, v: string) {
  editing.value = k
  draft.value = v
  guide.value?.settle('listening')
}
function save(i: number) {
  if (draft.value.trim()) KNOWS.value[i]!.v = draft.value.trim()
  editing.value = ''
  guide.value?.settle(null)
  guide.value?.feel('saved')
}
function forget(i: number) {
  KNOWS.value.splice(i, 1)
  guide.value?.feel('forgot')
}
function colour(id: string) {
  setAccent(id)
  guide.value?.react('cheer')
}
</script>

<template>
  <main class="scene you">
    <aside class="you-left">
      <TiltCard :width="320" :height="400" :corner="28">
        <div class="me">
          <h4>Riya’s<br />Funda</h4>
          <small>{{ persona.aim }}</small>
          <div class="me-disc"><Guide ref="guide" :size="168" tone="Moon" /></div>
        </div>
      </TiltCard>
      <div class="swatches" role="radiogroup" aria-label="Your colour">
        <button v-for="c in COLOURS" :key="c.id" class="swatch" role="radio" :aria-checked="accentId === c.id" :aria-label="c.label" :class="{ on: accentId === c.id }" :style="{ background: c.dot }" @click="colour(c.id)" />
      </div>
    </aside>

    <section class="you-right">
      <div v-reveal class="t-stagger"><h1 class="t-stagger-line t-stagger-line--1">What I know about you</h1><p class="lead t-stagger-line t-stagger-line--2">Everything here shapes your plan. Change or remove anything.</p></div>
      <TransitionGroup tag="ul" name="forget" class="knows">
        <li v-for="(n, i) in KNOWS" :key="n.k" :class="n.c">
          <span class="know-i"><Icon :name="n.i" :size="18" /></span>
          <small>{{ n.k }}</small>
          <form v-if="editing === n.k" class="know-edit" @submit.prevent="save(i)">
            <input v-model="draft" :aria-label="n.k" autofocus />
            <button class="pill small paper">Save</button>
          </form>
          <template v-else>
            <b>{{ n.v }}</b>
            <span class="know-acts">
              <button class="pill small ghosted" @click="edit(n.k, n.v)"><Icon name="pen" :size="13" /> Edit</button>
              <button class="pill small ghosted" @pointerenter="guide?.feel('forgetting')" @click="forget(i)">Forget</button>
            </span>
          </template>
        </li>
      </TransitionGroup>

      <h3>Proof so far</h3>
      <div class="proof">
        <div v-for="(p, i) in PROOF" :key="p.t" class="proof-item">
          <b>{{ p.t }}</b>
          <i><u :style="{ '--v': p.v, '--d': `${500 + i * 90}ms` }" /></i>
          <small>{{ p.s }}</small>
        </div>
      </div>
    </section>
  </main>
</template>
