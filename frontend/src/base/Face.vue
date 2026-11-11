<script setup lang="ts">
/** The professor at icon size, wearing the mood of whatever this row is about. */
import { computed } from 'vue'
import FundaAvatar from '@/funda/FundaAvatar.vue'
import { MOODS, type Mood, type MoodId } from './moods'

const props = withDefaults(defineProps<{ mood: MoodId; size?: number; tone?: string }>(), { size: 40, tone: 'Moon' })
const m = computed<Mood>(() => MOODS[props.mood])
</script>

<template>
  <FundaAvatar class="face" :state="m.state" :expression="m.expression ?? 'neutre'" :size="size" :tone="tone" />
</template>
