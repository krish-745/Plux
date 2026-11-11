<script setup lang="ts">
/** A skill you can hold. What it looks like says how far it has been proven, so a card you only claimed never looks like one you earned. */
import Dim from './Dim.vue'
import Icon from './Icon.vue'
import { PROOF_WORD, WEIGHT_WORD, earns, maths, type Proof, type Skill } from './journey'

const props = defineProps<{ skill: Skill; big?: boolean; proof?: Proof; note?: string }>()
const shown = () => props.proof ?? props.skill.proof
</script>

<template>
  <div class="sc" :class="[shown(), skill.weight, { big }]">
    <span class="sc-top">
      <span class="sc-pts"><Icon name="bolt" bold :size="12" />{{ earns(skill) }}</span>
      <em>{{ WEIGHT_WORD[skill.weight] }}</em>
    </span>
    <span class="sc-art"><Dim :name="skill.art" :size="96" /></span>
    <span class="sc-foot">
      <b>{{ skill.t }}</b>
      <small>{{ note ?? PROOF_WORD[shown()] }}</small>
    </span>
    <span v-if="big" class="sc-more">
      <span>{{ skill.ev }}</span>
      <span class="sc-sum">{{ maths(skill) }} a check</span>
      <span v-if="skill.courses.length" class="sc-courses"><i v-for="c in skill.courses" :key="c.code + c.t">{{ c.code }}</i></span>
      <a href="#board" class="pill small dark sc-go">{{ shown() === 'fading' ? 'Review' : shown() === 'new' ? 'Start' : 'Practise' }}</a>
    </span>
  </div>
</template>
