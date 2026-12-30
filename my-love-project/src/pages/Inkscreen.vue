<script setup lang="ts">
import { computed } from 'vue'
import { useRoute } from 'vue-router'

const route = useRoute()
const configuring = computed(() => route.name === 'inkscreen-wifi')
const previewing = computed(() => route.name === 'inkscreen-preview')
</script>

<template>
  <main class="central gift-page" :class="{ configuring }">
    <h1>精心的礼物，是爱意的表达</h1>
    <ol v-if="!configuring" class="gift-steps" aria-label="制作礼物">
      <li :class="{ current: !previewing, done: previewing }" :aria-current="!previewing ? 'step' : undefined">
        <span aria-hidden="true">
          <svg v-if="previewing" viewBox="0 0 24 24"><path d="m5 12 5 5 9-10"/></svg>
          <template v-else>1</template>
        </span>
        编辑礼物
      </li>
      <li :class="{ current: previewing }" :aria-current="previewing ? 'step' : undefined">
        <span aria-hidden="true">2</span>
        七色预览
      </li>
      <li aria-disabled="true" aria-label="发布到相框，暂未开放" title="发布到相框暂未开放">
        <span aria-hidden="true">
          <svg viewBox="0 0 24 24">
            <rect x="5" y="10" width="14" height="11" rx="3"/>
            <path d="M8 10V7a4 4 0 1 1 8 0v3m-4 5v2"/>
          </svg>
        </span>
        发布到相框
      </li>
    </ol>
    <router-view/>
  </main>
</template>

<style scoped>
.gift-page {
  --ink: #304456;
  --muted: #627783;
  --accent: #11795f;
  --line: #e2ebe9;
  --serif: 'Noto Serif SC', 'Songti SC', SimSun, serif;
  --sans: system-ui, 'Microsoft YaHei', sans-serif;
  --shadow: 0 8px 16px #334e6010, 0 3px 6px #334e6006;
  box-sizing: border-box;
  width: min(980px, 100%);
  margin: 0 auto;
  padding: clamp(20px, 3vw, 40px) clamp(12px, 3vw, 28px) 12px;
  color: var(--ink);
}

h1 {
  display: flex;
  align-items: center;
  justify-content: center;
  gap: .6em;
  text-align: center;
  font: 700 clamp(18px, 4.8vw, 28px)/1.6 var(--serif);
  letter-spacing: .04em;
}

h1::before, h1::after {
  content: '';
  width: min(8vw, 54px);
  height: 1px;
  background: linear-gradient(to right, transparent, #a2dccc);
}
h1::after { transform: scaleX(-1); }

.gift-steps,
.gift-steps li,
.gift-steps span {
  display: flex;
  align-items: center;
  justify-content: center;
}

.gift-steps {
  color: var(--muted);
  margin: 20px auto 28px;
  font: 500 15px/1.5 var(--sans);
}

.gift-steps li { gap: 8px; }
.gift-steps li + li::before {
  content: '';
  width: clamp(30px, 6vw, 76px);
  height: 1px;
  background: #dbe4e5;
  margin: 0 10px 0 18px;
}

.gift-steps span {
  width: 28px;
  height: 28px;
  background: #f0f4f5;
  border-radius: 50%;
  font-weight: 600;
  font-size: 14px;
}

.gift-steps svg {
  width: 16px;
  fill: none;
  stroke: currentColor;
  stroke-width: 2;
  stroke-linecap: round;
  stroke-linejoin: round;
}
.gift-steps .current, .gift-steps .done { color: var(--accent); font-weight: 650; }
.gift-steps .current span { background: var(--accent); color: white; }
.gift-steps .done span { background: #def6ed; }
.gift-steps li.current::before { background: #8fd1ba; }
.configuring { max-width: 800px; }
.configuring h1 { margin-bottom: 24px; }

@media (max-width: 560px) {
  .gift-steps { margin: 16px 0 20px; font-size: 13px; }
  .gift-steps li { gap: 5px; }
  .gift-steps li + li::before {
    width: clamp(8px, 4vw, 22px);
    margin: 0 2px 0 7px;
  }
  .gift-steps span { width: 23px; height: 23px; font-size: 12px; }
}
@media (max-width: 360px) {
  .gift-steps { font-size: 12px; }
  h1::before, h1::after { display: none; }
}
</style>
