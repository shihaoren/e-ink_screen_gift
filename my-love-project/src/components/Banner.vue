<script setup lang="ts">
import { fallbackImage } from "@/assets/localMedia"

</script>

<template>
  <div class="header-wrap">
    <div class="header">
      <div class="logo">
        <h1><router-link class="alogo" to="/" aria-label="返回首页">dudu v5.2.0</router-link></h1>
      </div>
      <div class="word">
        <span class="wenan">喜欢花 喜欢浪漫 喜欢你~</span>
      </div>
    </div>
  </div>

  <div class="bg-wrap">
    <div class="bg-img">
      <div class="central central-800">
        <div
            class="middle animated fadeInDown ">
          <div class="img-male">
            <img :src="'/local-media/left'" @error="fallbackImage" draggable="false" alt=""/>
            <span>dudu</span>
          </div>
          <div class="love-icon">
            <img src="../../public/style/img/like.svg" draggable="false" alt=""/>
          </div>
          <div class="img-female">
            <img :src="'/local-media/right'" @error="fallbackImage" draggable="false" alt="">
            <span>beiyi</span>
          </div>
        </div>
      </div>
      <svg class="waves" xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink"
           viewBox="0 24 150 28" preserveAspectRatio="none" shape-rendering="auto">
        <defs>
          <path id="gentle-wave" d="M-160 44c30 0 58-18 88-18s 58 18 88 18 58-18 88-18 58 18 88 18 v44h-352z" />
        </defs>
        <g class="parallax">
          <use xlink:href="#gentle-wave" x="48" y="0" fill="rgba(255,255,255,0.7" />
          <use xlink:href="#gentle-wave" x="48" y="3" fill="rgba(255,255,255,0.5)" />
          <use xlink:href="#gentle-wave" x="48" y="5" fill="rgba(255,255,255,0.3)" />
          <use xlink:href="#gentle-wave" x="48" y="7" fill="#fff" />
        </g>
      </svg>
    </div>
  </div>
</template>
<style scoped>

</style>