<script setup lang="ts">
import littleIcon from '../../public/style/img/card/likegirl_card_1.svg'
import leavingIcon from '../../public/style/img/card/likegirl_card_2.svg'
import aboutIcon from '../../public/style/img/card/likegirl_card_3.svg'
import giftIcon from '../../public/style/img/card/likegirl_card_4.svg'
import listIcon from '../../public/style/img/card/likegirl_card_5.svg'
</script>
<template>
  <div class="card-wrap">
    <div class="row central">
      <router-link to="/little" tag="div"
          class="card col-lg-4 col-sm-12 col-sm-x-12 flex-h animated fadeInUp">
        <img :src="littleIcon">
        <div class="text">
          <span>点点滴滴</span>
          <p>有人愿意听你碎碎念念也很浪漫</p>
        </div>
      </router-link>
      <router-link to="/list" tag="div"
          class="card col-lg-4 col-sm-12 col-sm-x-12 flex-h animated fadeInUp">
        <img :src="listIcon" alt="">
        <div class="text">
          <span>Love List</span>
          <p>恋爱列表 你我之间的约定</p>
        </div>
      </router-link>
      <router-link to="/about" tag="div"
          class="card col-lg-4 col-sm-12 col-sm-x-12 flex-h animated fadeInUp">
        <img :src="aboutIcon" alt="">
        <div class="text">
          <span>关于我们</span>
          <p>我们之间认识的经历回忆</p>
        </div>
      </router-link>
      <router-link to="/inkscreen" tag="div"
          class="card col-lg-6 col-12 col-sm-12 flex-h animated fadeInUp">
        <img :src="giftIcon" alt="">
        <div class="text">
          <span>秘密</span>
          <p>这是一份神秘的礼物 用心</p>
        </div>
      </router-link>
      <router-link to="/leaving" tag="div"
          class="card col-lg-6 col-12 col-sm-12 flex-h animated fadeInUp">
        <img :src="leavingIcon" alt="">
        <div class="text">
          <span>留言板</span>
          <p>在这里写下我们的留言</p>
        </div>
      </router-link>
    </div>
  </div>
</template>

<style scoped>

</style>