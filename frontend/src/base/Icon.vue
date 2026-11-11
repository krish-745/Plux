<script setup lang="ts">
/** UI icons: mx-icons, linear unless bold is asked for. */
import { ICONS } from './icons'

const props = withDefaults(defineProps<{ name: string; size?: number; bold?: boolean }>(), { size: 20 })
</script>

<template>
  <svg :width="props.size" :height="props.size" viewBox="0 0 24 24" fill="none" aria-hidden="true" v-html="props.bold ? ICONS[props.name]?.b : ICONS[props.name]?.l" />
</template>
