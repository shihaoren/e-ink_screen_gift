<script setup lang="ts">
import { fallbackImage } from "@/assets/localMedia"

</script>

<template>
  <div class="central central-800 bg">
    <div class="title mt-2rem">
      <h1>在这里写下我们的留言</h1>
    </div>
    <h3>已收到 <b>1</b> 条留言<i class="jiequ"></i></h3>
    <div class="row">
      <div class="card col-lg-12 col-md-12 col-sm-12 col-sm-x-12">
        <div class="leavform animated fadeInUp delay-03s">
          <div class="textinfo">
            <div class="MsgTopInfo">
              <i class="time">
                今天</i>
            </div>
            <div class="user_info">
              <img :src="'/local-media/left'" @error="fallbackImage">
              <span class="name">嘟嘟</span>
            </div>
            <div class="text">测试一下捏</div>
          </div>
        </div>
        <form @submit.prevent>
          <textarea disabled name="text" id="wenben" rows="8" placeholder="请输入您的留言内容..."></textarea>
          <div class="input-sub">
            <button type="button" disabled title="暂未接入新服务" id="leavingPost" class="tijiao">提交留言
              <svg  t="1717899795089" class="icon"
                   viewBox="0 0 1024 1024" version="1.1" xmlns="http://www.w3.org/2000/svg"
                   p-id="28276" width="200" height="200">
                <path d="M620.8 179.2c12.8 12.8 6.4 32-6.4 44.8-19.2 6.4-38.4 6.4-44.8-12.8-44.8-70.4-128-115.2-217.6-115.2-140.8 0-256 115.2-256 256 0 89.6 44.8 166.4 115.2 217.6 19.2 6.4 19.2 25.6 12.8 38.4-12.8 19.2-32 19.2-44.8 12.8C89.6 563.2 32 460.8 32 352c0-179.2 140.8-320 320-320 108.8 0 211.2 57.6 268.8 147.2zM326.4 332.8l243.2 601.6 83.2-243.2c6.4-19.2 19.2-32 38.4-38.4L934.4 576 326.4 332.8z m25.6-57.6L960 518.4c32 12.8 51.2 51.2 38.4 83.2-6.4 19.2-19.2 32-38.4 38.4l-243.2 83.2L633.6 960c-12.8 32-44.8 51.2-83.2 38.4-19.2-6.4-32-19.2-38.4-38.4L268.8 358.4c-12.8-32 6.4-70.4 38.4-83.2 12.8-6.4 32-6.4 44.8 0z"
                    fill="#ffffff" p-id="28277"></path>
              </svg>
            </button>
          </div>
        </form>
      </div>
    </div>
  </div>
</template>

<style scoped>
.central.bg {
  background: #fff;
  border-radius: 2rem;
  padding: 1rem 2rem;
  box-shadow: 0 8px 12px #ebedf0;
  border: 1px solid rgba(208, 206, 206, 0.4) !important;
}

</style>