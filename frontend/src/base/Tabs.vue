<script setup lang="ts">
/** A segmented control with the transitions.dev sliding pill. */
import { nextTick, onBeforeUnmount, onMounted, ref, watch } from 'vue'

const props = defineProps<{ options: { id: string; label: string }[]; modelValue: string; label: string; quiet?: boolean }>()
const emit = defineEmits<{ 'update:modelValue': [string] }>()
const bar = ref<HTMLElement | null>(null)
const pill = ref<HTMLElement | null>(null)

function place(animate: boolean) {
  const p = pill.value
  const on = bar.value?.querySelector<HTMLElement>('[aria-selected="true"]')
  if (!p || !on) return
  if (!animate) p.style.transition = 'none'
  p.style.transform = `translateX(${on.offsetLeft}px)`
  p.style.width = `${on.offsetWidth}px`
  if (!animate) {
    void p.offsetWidth
    p.style.transition = ''
  }
}
const still = () => place(false)
watch(() => props.modelValue, () => nextTick(() => place(true)))
onMounted(() => {
  still()
  void document.fonts?.ready.then(still)
  window.addEventListener('resize', still)
})
onBeforeUnmount(() => window.removeEventListener('resize', still))
</script>

<template>
  <div ref="bar" class="t-tabs" :class="{ quiet }" role="tablist" :aria-label="label">
    <span ref="pill" class="t-tabs-pill" aria-hidden="true" />
    <button v-for="o in options" :key="o.id" type="button" class="t-tab" role="tab" :aria-selected="modelValue === o.id ? 'true' : 'false'" @click="emit('update:modelValue', o.id)">{{ o.label }}</button>
  </div>
</template>
