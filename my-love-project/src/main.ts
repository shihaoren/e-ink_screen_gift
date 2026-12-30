import './assets/site.css'
import './assets/main.css'
import './assets/responsive.css'

import { createApp } from 'vue'
import { createPinia } from 'pinia'

import favicon from '../public/favicon.ico'
import App from './App.vue'
import router from './router'

const icon = document.createElement('link')
icon.rel = 'icon'
icon.href = favicon
document.head.appendChild(icon)

createApp(App).use(createPinia()).use(router).mount('#app')
