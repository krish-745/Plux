<script setup lang="ts">
/** transitions.dev number pop-in. The last two digits ride in a beat behind the rest. */
import { computed, nextTick, ref, watch } from 'vue'

const props = defineProps<{ value: number | string }>()
const digits = computed(() => String(props.value).split(''))
const group = ref<HTMLElement | null>(null)

watch(() => props.value, async () => {
  const g = group.value
  if (!g) return
  g.classList.remove('is-animating')
  await nextTick()
  void g.offsetHeight
  g.classList.add('is-animating')
})
const stagger = (i: number) => (i === digits.value.length - 2 ? '1' : i === digits.value.length - 1 ? '2' : undefined)
</script>

<template>
  <span ref="group" class="count t-digit-group is-animating"><span v-for="(d, i) in digits" :key="i" class="t-digit" :data-stagger="stagger(i)">{{ d }}</span></span>
</template>
