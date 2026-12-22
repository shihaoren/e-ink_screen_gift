<script setup lang="ts">

import Banner from "@/components/Banner.vue";
import Header from "@/components/Header.vue";
import Body from "@/components/Body.vue";
</script>

<template>
  <Header></Header>
  <Banner></Banner>
  <div id="pjax-container">
    <RouterView/>
  </div>
</template>

<style scoped>
</style>
