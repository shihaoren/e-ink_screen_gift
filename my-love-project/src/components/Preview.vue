<script setup lang="ts">
import { onMounted, ref, computed } from "vue";
import { useInkStore } from "@/stores/Ink.ts";
import type { InkScreen } from "@/Interface/InkScreen.ts";
import router from "@/router";
import { Lunar,SolarUtil} from 'lunar-typescript'
import service from "@/utils/request.ts";
import type {RealtimeWeather} from "@/Interface/Weather.ts";
import axios from "axios";

const inkStore = useInkStore()
// 存储天气图标路径
const weatherIcon = ref<string>('/weather/未知.png')

const inkScreen = ref<InkScreen>()
onMounted(() => {
  if (inkStore.inkScreenData) {
    inkScreen.value = inkStore.inkScreenData
  }
  getWeatherInfo();
})
const getWeatherInfo = () =>{
  service.get('/server/weather/getWeatherInfo',{
    params:{
      city:"杭州"
    }
  }).then(res => {
    const weather: RealtimeWeather = res.data
    weatherIcon.value =  getWeatherIcon(weather.info);
  })
}

// 根据天气info选择图标
function getWeatherIcon(info: string | null): string {
  if (!info) return '/weather/未知.png'
  if (info.includes('晴')) return '/weather/晴.png'
  if (info.includes('云') || info.includes('阴')) return '/weather/云.png'
  if (info.includes('雨')) return '/weather/雨.png'
  if (info.includes('雪')) return '/weather/雪.png'
  if (info.includes('雾') || info.includes('霾')) return '/weather/雾.png'
  if (info.includes('冰')) return '/weather/冰.png'
  if (info.includes('沙') || info.includes('尘')) return '/weather/沙.png'
  return '/weather/未知.png'
}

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
  const moonImage = `/weather/moon_${luCount}.png`

  return {
    month,
    day,
    daysInYear,
    totalDay,
    weekday: `星期${weekday}`,
    lunar: lunar.getMonthInChinese() + lunar.getDayInChinese(),
    moonImage
  }
})


const exportImage = async () => {

  if (!inkScreen.value?.img) {
    alert('没有图片可上传');
    return;
  }

  // 将 base64 转换为 Blob
  const base64 = inkScreen.value.img;
  const arr = base64.split(',');
  const mime = arr[0].match(/:(.*?);/)?.[1] || 'image/png';
  const bstr = atob(arr[1]);
  let n = bstr.length;
  const u8arr = new Uint8Array(n);
  while (n--) {
    u8arr[n] = bstr.charCodeAt(n);
  }
  const file = new File([u8arr], `${inkScreen.value.title}___${inkScreen.value.text}.png`, { type: mime });

  // 上传
  const formData = new FormData();
  formData.append('file', file);

  try {
    const res = await axios.post('https://dicerun.cn/server/epaper/upload', formData, {
      headers: { 'Content-Type': 'multipart/form-data' }
    });
    console.log('上传结果:', res.data);
    alert('上传成功');
  } catch (err: any) {
    console.error('上传失败', err);
    alert('上传失败：' + err.message);
  }
};

const gotoEdit = ()=>{
  router.go(-1)
}
</script>

<template>
    <div class="card col-lg-12 col-md-12 col-sm-12 col-sm-x-12">
      <div class="image-placeholder">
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
                <img src="/weather/日历.png" alt="" class="logo"/>
              </div>
              <span class="creator-name">©Jimmy</span>
              <span class="progress">{{ currentDate.daysInYear }}/{{  currentDate.totalDay}}</span>
            </div>
          </div>
        </div>
      </div>
      <div class="button-container">
        <button class="btn btn-preview" @click="gotoEdit">返回编辑</button>
        <button class="btn btn-preview" @click="exportImage">确定</button>
      </div>
    </div>
</template>

<style scoped>
.card {
  background: #fff;
  border-radius: 2rem;
  padding: 1rem 2rem;
  box-shadow: 0 8px 12px #ebedf0;
  border: 1px solid rgba(208, 206, 206, 0.4) !important;
}

.central {
  display: flex;
  flex-direction: column;
  align-items: center;
  padding: 2rem;
}

.title h1 {
  color: #333;
  font-size: 2rem;
  text-align: center;
  margin: 0;
}

.row {
  width: 100%;
  max-width: 900px;
}

.card {
  background: #fff;
  border-radius: 2rem;
  padding: 2rem 1rem;
  box-shadow: 0 8px 12px #ebedf0;
  border: 1px solid rgba(208, 206, 206, 0.4) !important;
  display: flex;
  flex-direction: column;
  align-items: center;
}

.image-placeholder {
  background: #f5f5f5;
  border: 2px dashed #ddd;
  display: flex;
  align-items: center;
  justify-content: center;
  color: #999;
  font-size: 1.2rem;
  font-weight: bold;
  width: 100%;
}

.button-container {
  display: flex;
  gap: 5rem;
  justify-content: center;
  flex-wrap: wrap;
}

.btn {
  padding: 0.5rem 3rem;
  border: none;
  border-radius: 0.5rem;
  background: #000;
  color: #fff;
  font-size: 1.3rem;
  box-shadow: 0 2px 10px 0 rgb(92 92 92 / 44%);
  font-family: 'Noto Serif SC', serif;
  font-weight: 700;
  margin-top: 10px;
  cursor: pointer;
}


.btn-preview {
  background: #2196F3;
  color: white;
}

.btn-preview:hover {
  background: #1976D2;
  transform: translateY(-2px);
}

* {
  margin: 0;
  padding: 0;
  box-sizing: border-box;
}

body {
  font-family: 'Microsoft YaHei', Arial, sans-serif;
  height: 100vh;
  background: linear-gradient(to bottom, #f0f9ff, #fefce8);
  overflow: hidden;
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

  .button-container {
    flex-direction: column;
    gap: 1rem;
    width: 100%;
  }

  .btn {
    width: 100%;
    padding: 0.75rem 1rem;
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