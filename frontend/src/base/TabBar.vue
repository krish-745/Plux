<script setup lang="ts">
/** The tabs inside the floating bar: bold icon over a small bold label, one soft pill that slides. The bar around them belongs to TopBar, because it turns into the prompt. */
import { computed } from 'vue'
import Icon from './Icon.vue'

const props = defineProps<{ screen: string }>()
const TABS = [
  { id: 'today', label: 'Today', icon: 'home' },
  { id: 'map', label: 'Plan', icon: 'map' },
  { id: 'board', label: 'Board', icon: 'board' },
  { id: 'you', label: 'You', icon: 'user' }
]
const at = computed(() => Math.max(0, TABS.findIndex((t) => t.id === props.screen)))
</script>

<template>
  <nav class="tabbar" aria-label="Sections">
    <ul :style="{ '--at': at }">
      <li v-for="(t, i) in TABS" :key="t.id" :style="{ '--d': i - 1.5 }">
        <a :href="`#${t.id}`" :class="{ on: screen === t.id }" :aria-current="screen === t.id ? 'page' : undefined"><Icon :name="t.icon" bold :size="26" /><span>{{ t.label }}</span></a>
      </li>
    </ul>
  </nav>
</template>
