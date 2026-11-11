<script setup lang="ts">
import { computed, ref } from 'vue'
import { EXPRESSIONS, type ExpressionId } from '@/bot/expressions'
import { POSES, SEQUENCE, type StateId } from '@/bot/states'
import { t } from '@/i18n'
import FundaAvatar from './FundaAvatar.vue'
import { TONES } from './ink'
import { CUT } from './register'

const KEPT = SEQUENCE.filter((id) => !CUT.has(id))

const SURFACES: Record<string, string> = {
  Paper: 'var(--color-off-white)',
  Dark: 'var(--color-black)',
  Iris: 'var(--gradient-iris)',
  Abyss: 'var(--gradient-abyss)'
}

const state = ref<StateId>('idle')
const playing = ref(false)
const expression = ref<ExpressionId>('neutre')
const tone = ref('Ink')
const follow = ref(true)
const surface = ref('Paper')
/** Thumbnails sit on paper tiles, so paper-toned avatars show there in ink. */
const thumb = computed(() => (tone.value === 'Paper' ? 'Ink' : tone.value))

function pickSurface(id: string) {
  surface.value = id
  if (id === 'Dark') tone.value = 'Paper'
  else if (tone.value === 'Paper') tone.value = 'Ink'
}

const reduced = window.matchMedia('(prefers-reduced-motion: reduce)').matches
const frozenAt = computed(() => (reduced ? POSES.idle : undefined))

function pickState(id: StateId) {
  playing.value = false
  state.value = id
}

function pickExpression(id: ExpressionId) {
  playing.value = false
  state.value = 'idle'
  expression.value = id
}
</script>

<template>
  <main class="lab">
    <section class="stage">
      <div class="surface" :style="{ background: SURFACES[surface] }">
        <FundaAvatar
          v-model:state="state"
          :size="340"
          :expression="expression"
          :tone="tone"
          :playing="playing"
          :follow="follow"
          :frozen-at="frozenAt"
        />
      </div>
      <p class="now">{{ t(`states.${state}`) }}</p>
      <div class="actions">
        <button :class="{ on: playing }" @click="playing = !playing">Play all</button>
        <button :class="{ on: follow }" @click="follow = !follow">Follow pointer</button>
      </div>
      <div class="actions">
        <button v-for="(_, id) in TONES" :key="id" :class="{ on: tone === id }" @click="tone = id">{{ id }}</button>
      </div>
      <div class="actions">
        <button v-for="(_, id) in SURFACES" :key="id" :class="{ on: surface === id }" @click="pickSurface(id)">{{ id }}</button>
      </div>
    </section>

    <section class="boards">
      <h2>States</h2>
      <div class="grid">
        <button
          v-for="id in KEPT"
          :key="id"
          class="tile"
          :class="{ on: !playing && state === id }"
          @click="pickState(id)"
        >
          <FundaAvatar :state="id" :size="92" :frozen-at="POSES[id]" :tone="thumb" />
          <span>{{ t(`states.${id}`) }}</span>
        </button>
      </div>

      <h2>Expressions</h2>
      <div class="grid">
        <button
          v-for="e in EXPRESSIONS"
          :key="e.id"
          class="tile"
          :class="{ on: !playing && state === 'idle' && expression === e.id }"
          @click="pickExpression(e.id)"
        >
          <FundaAvatar state="idle" :size="92" :frozen-at="POSES.idle" :expression="e.id" :tone="thumb" />
          <span>{{ t(`expressions.${e.id}`) }}</span>
        </button>
      </div>
    </section>
  </main>
</template>

<style>
body {
  margin: 0;
  background: #fff;
  color: var(--color-black);
  font-family: -apple-system, system-ui, sans-serif;
}
.lab {
  display: grid;
  grid-template-columns: minmax(0, 1fr) minmax(0, 1fr);
  gap: 24px;
  padding: 24px;
  min-height: 100vh;
  box-sizing: border-box;
}
.stage {
  position: sticky;
  top: 24px;
  align-self: start;
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 10px;
}
.surface {
  display: grid;
  place-items: center;
  width: 100%;
  max-width: 460px;
  aspect-ratio: 1;
  border-radius: 28px;
  transition: background 400ms ease;
}
.surface canvas {
  max-width: 100%;
}
.now {
  margin: 0;
  opacity: 0.72;
  font-size: 14px;
}
.actions {
  display: flex;
  flex-wrap: wrap;
  justify-content: center;
  gap: 6px;
}
button {
  font: inherit;
  font-size: 13px;
  color: inherit;
  background: rgb(0 0 0 / 0.06);
  border: 0;
  border-radius: var(--button-radius);
  padding: 7px 13px;
  cursor: pointer;
  transition: background-color 200ms ease, transform 150ms ease;
}
button:active {
  transform: scale(0.97);
}
button.on {
  background: var(--color-black);
  color: var(--color-off-white);
  box-shadow: var(--button-shadow), var(--button-inset-shadow);
}
h2 {
  font-size: 13px;
  font-weight: 500;
  opacity: 0.6;
  margin: 18px 0 8px;
}
h2:first-child {
  margin-top: 0;
}
.grid {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(104px, 1fr));
  gap: 8px;
}
.tile {
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 2px;
  border-radius: var(--radius-lg);
  padding: 8px 4px;
  background: var(--color-off-white);
}
.tile.on {
  background: var(--color-off-white);
  color: inherit;
  box-shadow: inset 0 0 0 1.5px var(--color-black);
}
.tile span {
  font-size: 12px;
  opacity: 0.8;
}
@media (max-width: 760px) {
  .lab {
    grid-template-columns: minmax(0, 1fr);
    padding: 16px;
  }
  .stage {
    position: static;
  }
}
@media (prefers-reduced-motion: reduce) {
  button,
  .surface {
    transition: none;
  }
}
</style>
