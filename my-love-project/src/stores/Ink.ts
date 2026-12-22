import { ref, computed } from 'vue'
import { defineStore } from 'pinia'
import type {InkScreen} from "@/Interface/InkScreen.ts";

export const useInkStore = defineStore('ink', {
  state: () => ({
    inkScreenData: null as InkScreen | null
  }),
  actions: {
    setData(data: InkScreen) {
      this.inkScreenData = data
    }
  },
  persist: true
})
