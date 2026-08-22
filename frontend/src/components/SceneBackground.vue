<script setup lang="ts">
import { onBeforeUnmount, ref } from 'vue'

const scene = ref<HTMLElement | null>(null)
let frame = 0

function onPointerMove(event: PointerEvent): void {
  if (window.matchMedia('(prefers-reduced-motion: reduce)').matches) return
  if (frame) cancelAnimationFrame(frame)
  frame = requestAnimationFrame(() => {
    const element = scene.value
    if (!element) return
    const x = event.clientX / window.innerWidth - 0.5
    const y = event.clientY / window.innerHeight - 0.5
    element.style.setProperty('--bg-x', `${x * -22}px`)
    element.style.setProperty('--bg-y', `${y * -15}px`)
    element.style.setProperty('--glow-x', `${x * 34}px`)
    element.style.setProperty('--glow-y', `${y * 24}px`)
  })
}

function resetPosition(): void {
  const element = scene.value
  if (!element) return
  element.style.setProperty('--bg-x', '0px')
  element.style.setProperty('--bg-y', '0px')
  element.style.setProperty('--glow-x', '0px')
  element.style.setProperty('--glow-y', '0px')
}

onBeforeUnmount(() => {
  if (frame) cancelAnimationFrame(frame)
})
</script>

<template>
  <main
    ref="scene"
    class="scene-background"
    @pointermove="onPointerMove"
    @pointerleave="resetPosition"
  >
    <div class="scene-background__image" />
    <div class="scene-background__veil" />
    <div class="scene-background__glow" />
    <slot />
  </main>
</template>
