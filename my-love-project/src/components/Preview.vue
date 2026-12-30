<script setup lang="ts">
import { computed, onMounted, onUnmounted, ref } from 'vue'
import { useRouter } from 'vue-router'
import { useInkStore } from '@/stores/Ink'
import { Lunar, SolarUtil } from 'lunar-typescript'
import weatherIcon from '../../public/weather/未知.png'
import calendarIcon from '../../public/weather/日历.png'
import moon0 from '../../public/weather/moon_0.png'
import moon1 from '../../public/weather/moon_1.png'
import moon2 from '../../public/weather/moon_2.png'

const inkScreen = useInkStore().inkScreenData
const router = useRouter()
const hasDraft = Boolean(inkScreen.img || inkScreen.title?.trim() || inkScreen.text?.trim())
const status = ref<'empty' | 'loading' | 'ready' | 'offline' | 'invalid'>('empty')
const png = ref('')
const dimensions = ref('')
const error = ref('')
const enlarged = ref(false)
let pending: AbortController | undefined

function editAgain() {
  const edit = { name: 'inkscreen-edit' }
  if (window.history.state?.back === router.resolve(edit).fullPath) router.back()
  else router.replace(edit)
}

async function generate() {
  if (!hasDraft || pending) return
  const controller = new AbortController()
  pending = controller
  const timer = window.setTimeout(() => controller.abort(), 25000)
  status.value = 'loading'
  try {
    const { img, title, text } = inkScreen
    const response = await fetch('/api/v1/preview', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json', Accept: 'image/png' },
      body: JSON.stringify({ img, title, text }),
      cache: 'no-store',
      signal: controller.signal,
    })
    if (response.status === 422 || response.status === 413) {
      const problem = await response.json()
      const fields: Record<string, string> = { photo: '照片', title: '标题', text: '正文' }
      error.value = [fields[problem.field], problem.message || '请返回修改草稿。'].filter(Boolean).join(' · ')
      status.value = 'invalid'
      return
    }
    if (!response.ok || response.headers.get('content-type')?.split(';')[0] !== 'image/png') {
      throw new Error('Preview unavailable')
    }
    // 站点仅允许同源和 data: 图片。沿用现有策略，不放宽其他页面权限。
    const blob = await response.blob()
    const url = await new Promise<string>((resolve, reject) => {
      const reader = new FileReader()
      reader.onload = () => resolve(String(reader.result))
      reader.onerror = () => reject(reader.error)
      reader.readAsDataURL(blob)
    })
    const image = new Image()
    image.src = url
    await image.decode()
    if (controller.signal.aborted) throw new Error('Preview cancelled')
    dimensions.value = image.naturalWidth + ' × ' + image.naturalHeight
    png.value = url
    status.value = 'ready'
  } catch {
    if (pending === controller) status.value = 'offline'
  } finally {
    clearTimeout(timer)
    pending = undefined
  }
}

onMounted(generate)
onUnmounted(() => {
  pending?.abort()
  pending = undefined
})

// 获取当前日期
const currentDate = computed(() => {
  const now = new Date()
  const year = now.getFullYear()
  const month = now.getMonth() + 1
  const day = now.getDate()

  // 当年第几天
  const daysInYear = SolarUtil.getDaysInYear(year, month, day)
  // 当年总天数
  const totalDay = SolarUtil.getDaysOfYear(year)

  // 星期几
  const weekdays = ['日', '一', '二', '三', '四', '五', '六']
  const weekday = weekdays[now.getDay()]

  // 农历
  const lunar = Lunar.fromDate(now)
  const lunarDay = lunar.getDay() // 农历日

  // 月相（月亮图片）计算
  let luCount: number
  if (lunarDay <= 5 || lunarDay >= 26) {
    luCount = 0 // 新月
  } else if (lunarDay >= 11 && lunarDay <= 19) {
    luCount = 1 // 满月
  } else {
    luCount = 2 // 上弦或下弦
  }
  const moonImage = [moon0, moon1, moon2][luCount]

  return {
    month,
    day,
    daysInYear,
    totalDay,
    weekday: `星期${weekday}`,
    lunar: lunar.getMonthInChinese() + '月' + lunar.getDayInChinese(),
    moonImage
  }
})
</script>

<template>
    <div class="gift-preview">
      <div v-if="status === 'ready'" class="rendered">
        <div class="preview-heading">
          <h2>相框画面 <small>{{ dimensions }} px</small></h2>
          <button class="zoom" type="button" :aria-pressed="enlarged" @click="enlarged = !enlarged">
            <svg viewBox="0 0 24 24" aria-hidden="true">
              <circle cx="10" cy="10" r="7"/>
              <path d="m15 15 6 6M7 10h6"/><path v-if="!enlarged" d="M10 7v6"/>
            </svg>
            {{ enlarged ? '适应屏幕' : '放大查看' }}
          </button>
        </div>
        <div class="paper" :class="{ enlarged }" tabindex="0" aria-label="墨水屏画面">
          <img :src="png" alt="七色墨水屏预览" class="rendered-image" />
        </div>
      </div>
      <p v-else-if="status === 'loading'" class="notice" role="status">正在生成七色预览…</p>
      <p v-else-if="status === 'empty'" class="notice">还没有草稿，请先选择照片或填写文字。</p>
      <p v-else-if="status === 'invalid'" class="notice problem" role="alert">{{ error }}</p>
      <p v-else class="notice" role="status">七色预览暂时不可用，以下为本地预览，排版和颜色可能有差异。</p>
      <div v-if="status === 'offline'" class="image-placeholder">
        <div class="container" id="captureArea">
          <!-- 顶部图片区域 -->
          <div class="image-section">
            <img v-if="inkScreen?.img" :src="inkScreen.img" alt="显示图片" class="display-image" />
          </div>
          <!-- 中间内容区域 -->
          <div class="content-section">
            <!-- 左侧文字区域 -->
            <div class="text-section">
              <div class="main-text" v-if="inkScreen?.title">{{ inkScreen.title }}</div>
              <div class="divider" v-if="inkScreen?.title"></div>
              <div class="poem-text" v-if="inkScreen?.text">
                <div class="poem-line" v-for="(line, index) in inkScreen.text.split('\n')" :key="index">
                  {{ line }}
                </div>
              </div>
            </div>
            <!-- 右侧日历区域 -->
            <div class="calendar-section">
              <div class="weather-icons">
                  <img :src="weatherIcon" alt="" class="sun-icon"/>
                  <img :src="currentDate.moonImage" alt="" class="sun-icon"/>
              </div>
              <div class="date-display">
                <div class="date-numbers">
                  <span class="month">{{ currentDate.month }}</span>
                  <span class="day">{{ currentDate.day }}</span>
                </div>
                <div class="date-info">{{ currentDate.weekday }} {{ currentDate.lunar }}</div>
              </div>
            </div>
          </div>
          <!-- 底部制作人信息 -->
          <div class="footer-section">
            <div class="creator-info">
              <div class="logo">
                <img :src="calendarIcon" alt="" class="logo"/>
              </div>
              <span class="creator-name">©Jimmy</span>
              <span class="progress">{{ currentDate.daysInYear }}/{{  currentDate.totalDay}}</span>
            </div>
          </div>
        </div>
      </div>
      <p v-if="status === 'ready'" class="publish-note">
        暂未开放相框发布，可以先保存七色图。
      </p>
      <div class="actions">
        <button class="back" type="button" @click="editAgain">
          <svg viewBox="0 0 24 24" aria-hidden="true"><path d="M20 12H4m6 6-6-6 6-6"/></svg>
          返回编辑
        </button>
        <button v-if="status === 'offline'" class="primary" type="button" @click="generate">重试七色预览</button>
        <a v-if="status === 'ready'" class="primary" :href="png" download="gift.png">
          <svg viewBox="0 0 24 24" aria-hidden="true">
            <path d="M12 3v12m-5-5 5 5 5-5M4 15v5h16v-5"/>
          </svg>
          保存七色图
        </a>
      </div>
    </div>
</template>

<style scoped>
* { box-sizing: border-box; }
.gift-preview {
  padding: clamp(14px, 2vw, 24px);
  background: #fff;
  border-radius: 24px;
  border: 1px solid var(--line);
  box-shadow: var(--shadow);
  font: 15px/1.6 var(--sans);
}
.preview-heading {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 8px;
  margin-bottom: 12px;
}
.preview-heading h2 { font: 700 18px/1.5 var(--serif); }
.preview-heading small {
  display: inline-block;
  color: var(--muted);
  font: 14px var(--sans);
  margin-left: 8px;
}
.paper {
  background: #f4f8f8;
  border: 1px solid var(--line);
  border-radius: 16px;
  overflow: auto;
  padding: clamp(6px, 1vw, 14px);
}
.rendered-image {
  display: block;
  margin: auto;
  max-width: 100%;
  max-height: 60vh;
  height: auto;
  width: auto;
  box-shadow: 0 2px 10px #1833481c;
}
.paper.enlarged { max-height: 68vh; }
.enlarged .rendered-image {
  max-width: none;
  max-height: none;
  width: max(135%, 76vh);
  image-rendering: pixelated;
}
.notice, .publish-note { text-align: center; color: var(--muted); }
.publish-note { font-size: 14px; margin-top: 16px; }
.notice { padding: 16px 0; }
.problem { color: #a33b28; }

.actions {
  display: flex;
  gap: 12px;
  margin: 16px auto 0;
  max-width: 420px;
  justify-content: center;
}
button, .primary {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  gap: 7px;
  min-height: 46px;
  cursor: pointer;
  color: var(--accent);
  font: 700 16px/1.5 var(--serif);
  background: transparent;
  border: 0;
}
.zoom { font: 500 14px var(--sans); flex: none; }
svg {
  width: 18px;
  fill: none;
  stroke: currentColor;
  stroke-width: 1.8;
  stroke-linecap: round;
  stroke-linejoin: round;
}
.actions > * {
  flex: 1;
  max-width: 210px;
  border-radius: 13px;
  padding: 8px;
}
.primary { background: var(--accent); color: white; }
.primary:hover { background: #0a684f; }
.back { background: #eaf6f2; }
.back:hover { background: #def1e9; }

@media (max-width: 420px) {
  .preview-heading small { display: block; margin: 2px 0 0; font-size: 12px; }
  .actions { gap: 8px; }
  .actions > * { font-size: 14px; gap: 5px; }
  .publish-note { font-size: 13px; }
}

/* 仅在服务不可用时展示浏览器排版。 */
.image-placeholder {
  display: flex;
  justify-content: center;
  background: #f5f5f5;
  border: 2px dashed #ddd;
  color: #777;
}
.container {
  width: 448px;
  height: 600px;
  display: flex;
  flex-direction: column;
}

/* 顶部图片区域 */
.image-section {
  height: 300px; /* 顶部图片固定高度 */
  overflow: hidden; /* 超出部分裁剪 */
  position: relative;
  flex: 1;
}

.display-image {
  width: 100%;
  height: 300px;
  object-fit: cover;
  object-position: center; /* 居中显示 */
}

/* 中间内容区域 */
.content-section {
  flex: 1;
  display: flex;
  min-height: 0;
}

/* 左侧文字区域 */
.text-section {
  flex: 1;
  padding: 20px;
  display: flex;
  flex-direction: column;
  justify-content: center;
  background: rgba(255, 255, 255, 0.7);
}

.main-text {
  color: #000000;
  font-size: 30px;
  line-height: 1.8;
  margin-bottom: 20px;
  font-weight: 300;
  word-wrap: break-word;
  overflow-wrap: break-word;
  hyphens: auto;
}

.divider {
  width: 150px;
  height: 2px;
  background: #0e0e0e;
  margin: 10px 0;
}

.poem-text {
  color: #000000;
  font-size: 25px;
  line-height: 2;
  font-weight: 300;
}

.poem-line {
  margin-bottom: 8px;
  word-wrap: break-word;
  overflow-wrap: break-word;
  hyphens: auto;
}

/* 右侧日历区域 */
.calendar-section {
  flex: 1;
  padding: 20px;
  display: flex;
  flex-direction: column;
  justify-content: center;
  align-items: center;
  background: rgba(255, 255, 255, 0.5);
}

.weather-icons {
  display: flex;
  gap: 30px;
  margin-bottom: 10px;
}

.sun-icon {
  width: 60px;
  height: 60px;
}

.sun-icon::before {
  content: '';
  position: absolute;
  top: 50%;
  left: 50%;
  transform: translate(-50%, -50%);
  width: 20px;
  height: 20px;
  background: #f59e0b;
  border-radius: 50%;
}

.date-display {
  text-align: center;
}

.date-numbers {
  display: flex;
  align-items: baseline;
  justify-content: center;
  gap: 8px;
  margin-bottom: 12px;
}

.month {
  font-size: 48px;
  color: #000000;
  font-weight: 300;
}

.day {
  font-size: 96px;
  color: #111827;
  font-weight: 700;
  line-height: 1;
}

.date-info {
  color: #000000;
  font-size: 20px;
  letter-spacing: 1px;
}

/* 底部制作人信息 */
.footer-section {
  padding: 10px;
  background: rgba(255, 255, 255, 0.9);
  display: flex;
  justify-content: center;
  align-items: center;
  border-top: 1px solid rgba(0, 0, 0, 0.1);
}

.creator-info {
  display: flex;
  align-items: center;
  gap: 8px;
}

.logo {
  width: 20px;
  height: 20px;
  display: flex;
  align-items: center;
  justify-content: center;
  color: white;
  font-size: 10px;
  font-weight: bold;
}

.creator-name {
  color: #000000;
  font-size: 20px;
}

.progress {
  color: #000000;
  font-size: 20px;
}


@media (max-width: 480px) {
  .image-placeholder {
    width: 100%;
    min-height: 400px;
  }

  .container {
    width: 330px;
  }

  .image-section {
    min-height: 100px;
  }

  .text-section, .calendar-section {
    padding: 15px;
  }

  .main-text {
    font-size: 14px;
    line-height: 1.6;
  }

  .poem-text {
    font-size: 12px;
    line-height: 1.8;
  }

  .day {
    font-size: 48px;
  }

  .month {
    font-size: 18px;
  }

  .date-info {
    font-size: 12px;
  }

  .footer-section {
    padding: 16px;
  }

  .creator-name, .progress {
    font-size: 12px;
  }

  .weather-icons {
    gap: 15px;
    margin-bottom: 20px;
  }

  .sun-icon, .moon-icon {
    transform: scale(0.8);
  }
}

/* 文字自动换行增强 */
.main-text, .poem-line {
  word-break: break-word;
  overflow-wrap: break-word;
  hyphens: auto;
}

/* 长文本滚动处理 */
.poem-text {
  max-height: 200px;
  overflow-y: auto;
}

.poem-text::-webkit-scrollbar {
  width: 4px;
}

.poem-text::-webkit-scrollbar-track {
  background: rgba(0,0,0,0.1);
  border-radius: 2px;
}

.poem-text::-webkit-scrollbar-thumb {
  background: rgba(0,0,0,0.3);
  border-radius: 2px;
}
</style>
