<script setup lang="ts">
import {onMounted, ref, watch} from "vue";
import service from "@/utils/request";
import type {LoveItem} from "@/Interface/LoveItem.ts";


 const loveList = ref<LoveItem[]>([])

const getLoveItemList = ()=>{
  service.get('/server/loveItem/getLoveItemList').then(res => {

    console.log(res);
    loveList.value = res.data
  })
}

const updateLoveItem = (loveItem :LoveItem)=>{
  service.post("/server/loveItem/updateLoveItem",loveItem).then(res => {
    console.log(res);
    getLoveItemList();
  })
}
onMounted(()=>{
  getLoveItemList();
})
const toggle = (id : number)=>{
  const item = loveList.value.find(i => i.id === id)
  if (item) {
    item.checkFlag = !item.checkFlag
    updateLoveItem({
      id: id,
      text:null,
      img:null,
      open:false,
      checkFlag: item.checkFlag
    })
  }
}
const text = ref<string | null>(null)

const submit = ()=>{
  let loveItem = {
    text: text.value,
  }
  service.post("/server/loveItem/insertLoveItem",loveItem).then(res => {
    console.log(res);
    getLoveItemList();
    text.value = null;
  })
}

const open = (id: number)=>{
  const item = loveList.value.find(i => i.id === id)
  if (item) {
    item.open = !item.open
  }
}


</script>

<template>
  <div class="central">
    <div class="title">
      <h1>总有些惊奇的际遇 比方说当我遇见你</h1>
    </div>
    <div class="row central central-800">

      <div class="card col-lg-12 col-md-12 col-sm-12 col-sm-x-12">
        <div class="list_texts animated fadeInUp delay-03s">
          <div class="lovelist ">
            <div v-for="item in loveList" :key="item.id">
              <li class="cike" >
                <i class="iconfont icon-chenggong2" :class="item.checkFlag ? 'com' : 'air'" @click="toggle(item.id)"></i> <span @click="open(item.id)">{{item.text}}</span>
              </li>
              <ul v-show="item.open">
                <li>
                  <img alt="" :src="item.img" v-if="item.img"/>
                </li>
              </ul>
            </div>
          </div>
        </div>
        <form @submit.prevent>
          <input name="text" id="wenben" rows="8" placeholder="请输入一起想做的事..." v-model="text"/>
          <div class="input-sub">
            <button type="button" id="leavingPost" class="tijiao" @click="submit">提交
              <svg style="width:1.3em;height: 1.3em;" t="1717899795089" class="icon"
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
#wenben {
  margin-top: 20px;
  box-sizing: border-box;
  padding: 0.8rem 1.5rem;
  width: 100%;
  resize: vertical;
  border-radius: 1rem;
  font-size: 1.1rem;
  background-size: 30%;
  background-color: #f3f4f6;
  transition: all 0.25s ease-in-out 0s;
  border: 1px solid #ddddddb8 !important;
  box-shadow: 0 2px 10px 0 rgb(148 147 147 / 15%);
  font-family: 'Noto Serif SC', serif;
  font-weight: 400;
}
.input-sub {
  text-align: right;
}

.tijiao {
  padding: 0.5rem 2rem;
  border: none;
  border-radius: 0.5rem;
  background: #000;
  color: #fff;
  font-size: 1.3rem;
  box-shadow: 0 2px 10px 0 rgb(92 92 92 / 44%);
  font-family: 'Noto Serif SC', serif;
  font-weight: 700;
  margin-top: 10px;
}
</style>