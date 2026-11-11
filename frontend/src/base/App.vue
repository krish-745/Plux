<script setup lang="ts">
import { DialRoot } from 'dialkit/vue'
import { computed, onBeforeUnmount, onMounted, ref } from 'vue'
import HomeScreen from './HomeScreen.vue'
import LandingScreen from './LandingScreen.vue'
import LearnBoard from './LearnBoard.vue'
import MapScreen from './MapScreen.vue'
import OnboardingScreen from './OnboardingScreen.vue'
import Sky from './Sky.vue'
import TopBar from './TopBar.vue'
import YouScreen from './YouScreen.vue'
import { useDials } from './dials'

useDials()

const SCREENS = [
  { id: 'landing', label: 'Landing', c: LandingScreen },
  { id: 'welcome', label: 'Onboarding', c: OnboardingScreen },
  { id: 'today', label: 'Home', c: HomeScreen },
  { id: 'map', label: 'Plan', c: MapScreen },
  { id: 'you', label: 'You', c: YouScreen },
  { id: 'board', label: 'Board', c: LearnBoard }
]
const read = () => (SCREENS.some((s) => `#${s.id}` === location.hash) ? location.hash.slice(1) : 'landing')
const screen = ref(read())
const sync = () => {
  screen.value = read()
  window.scrollTo(0, 0)
}
const current = computed(() => SCREENS.find((s) => s.id === screen.value)!.c)
const inApp = computed(() => ['today', 'map', 'you'].includes(screen.value))

onMounted(() => window.addEventListener('hashchange', sync))
onBeforeUnmount(() => window.removeEventListener('hashchange', sync))
</script>

<template>
  <div v-if="inApp" class="app-stage"><Sky /></div>
  <TopBar v-if="inApp" :screen="screen" />
  <Transition name="page" mode="out-in"><component :is="current" :key="screen" /></Transition>
  <nav class="proto" aria-label="Prototype screens">
    <a v-for="s in SCREENS" :key="s.id" :href="`#${s.id}`" :class="{ on: screen === s.id }">{{ s.label }}</a>
  </nav>
  <DialRoot position="bottom-right" theme="dark" :default-open="false" />
</template>
