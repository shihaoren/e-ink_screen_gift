<script setup lang="ts">
import { ref, onMounted, onUnmounted } from 'vue'

const startDate: Date = new Date('2025-07-12T20:07')

const days = ref<number>(0)
const hours = ref<number>(0)
const minutes = ref<number>(0)
const seconds = ref<string | number>('00')

function updateTime(): void {
  const now: Date = new Date()
  const diff: number = now.getTime() - startDate.getTime()

  const msPerDay = 24 * 60 * 60 * 1000
  const e_daysold: number = diff / msPerDay
  const daysold: number = Math.floor(e_daysold)
  const e_hrsold: number = (e_daysold - daysold) * 24
  const hrsold: number = Math.floor(e_hrsold)
  const e_minsold: number = (e_hrsold - hrsold) * 60
  const minsold: number = Math.floor(e_minsold)
  const secondsold: number = Math.floor((e_minsold - minsold) * 60)

  days.value = daysold
  hours.value = hrsold
  minutes.value = minsold
  seconds.value = secondsold < 10 ? `0${secondsold}` : secondsold
}

let timer: number | undefined

onMounted(() => {
  updateTime()
  timer = window.setInterval(updateTime, 1000)
})

onUnmounted(() => {
  if (timer) {
    clearInterval(timer)
  }
})
</script>

<template>
  <div class="time">
    <span >这是我们一起走过的</span>
    <b>{{ days }}天</b>
    <b>{{ hours }}时</b>
    <b>{{ minutes }}分</b>
    <b>{{ seconds }}秒</b>
  </div>
</template>

<style scoped>
.time {
  font-size: 18px;
}
.time b {
  margin-left: 5px;
}
</style>