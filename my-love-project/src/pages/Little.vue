<script setup lang="ts">
import { fallbackImage } from "@/assets/localMedia"

</script>

<template>
  <div class="central">
    <div class="title">
    </div>
    <div class="row central central-800">
      <div
          class="card col-lg-12 col-md-12 col-sm-12 col-sm-x-12 animated fadeInUp delay-03s">
        <div class="little_texts">
          <div class="top-title f2">相遇
            <svg class="little_icon" aria-hidden="true">
              <use xlink:href="#icon-zhankai"></use>
            </svg>
          </div>
          <div class="info">
                            <span>
                                <svg class="little_icon" aria-hidden="true">
                                    <use xlink:href="#icon-shoucang"></use>
                                </svg>
                                jimmy. <i>记录于</i> 2025-08-15</span>
          </div>
          <div class="line-top"></div>
          <div id="md-view" class="file">
            <hr>
            <img alt="" :src="'/local-media/memory'" @error="fallbackImage">
            <hr>
          </div>

        </div>
      </div>
    </div>
  </div>
</template>

<style scoped>

</style>