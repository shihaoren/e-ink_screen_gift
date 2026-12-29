import { defineStore } from 'pinia'
import type { InkScreen } from '@/Interface/InkScreen'

export const useInkStore = defineStore('ink', {
  state: () => ({
    inkScreenData: {} as InkScreen,
  }),
})
