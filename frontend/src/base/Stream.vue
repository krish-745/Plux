<script setup lang="ts">
/** transitions.dev streaming text: each word resolves through a soft blur, in order. */
import { computed, nextTick, onBeforeUnmount, onMounted, ref, watch } from 'vue'

const props = defineProps<{ text: string }>()
const words = computed(() => props.text.trim().split(/\s+/))
const box = ref<HTMLElement | null>(null)
let timer = 0

function run() {
  clearTimeout(timer)
  const spans = [...(box.value?.querySelectorAll<HTMLElement>('.t-stream-w') ?? [])]
  spans.forEach((s) => {
    s.style.transition = 'none'
    s.classList.remove('is-in')
  })
  void box.value?.offsetWidth
  spans.forEach((s) => (s.style.transition = ''))
  const gap = parseFloat(getComputedStyle(document.documentElement).getPropertyValue('--stream-gap')) || 60
  const next = (n: number) => {
    if (n >= spans.length) return
    spans[n]!.classList.add('is-in')
    timer = window.setTimeout(() => next(n + 1), gap)
  }
  next(0)
}
watch(() => props.text, () => nextTick(run))
onMounted(run)
onBeforeUnmount(() => clearTimeout(timer))
</script>

<template>
  <span ref="box" class="t-stream"><template v-for="(w, i) in words" :key="`${text}-${i}`"><span class="t-stream-w">{{ w }}</span>{{ ' ' }}</template></span>
</template>
