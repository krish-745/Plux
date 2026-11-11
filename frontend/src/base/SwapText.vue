<script setup lang="ts">
/** transitions.dev text swap: the old text leaves up, the new text arrives from below. */
import { nextTick, onBeforeUnmount, ref, watch } from 'vue'

const props = defineProps<{ text: string }>()
const shown = ref(props.text)
const el = ref<HTMLElement | null>(null)
let timer = 0

watch(() => props.text, (t) => {
  const e = el.value
  if (!e) {
    shown.value = t
    return
  }
  clearTimeout(timer)
  e.classList.add('is-exit')
  const dur = parseFloat(getComputedStyle(document.documentElement).getPropertyValue('--text-swap-dur')) || 150
  timer = window.setTimeout(async () => {
    shown.value = t
    e.classList.remove('is-exit')
    e.classList.add('is-enter-start')
    await nextTick()
    void e.offsetWidth
    e.classList.remove('is-enter-start')
  }, dur)
})
onBeforeUnmount(() => clearTimeout(timer))
</script>

<template><span ref="el" class="t-text-swap">{{ shown }}</span></template>
