<script setup lang="ts">
import { useRouter } from 'vue-router'


</script>

<template>
  <div class="central">
    <div class="title">
      <h1>精心的礼物,是爱意的表达</h1>
    </div>
    <div class="row central central-800">
      <router-view/>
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

.title {
  margin-bottom: 2rem;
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

</style>