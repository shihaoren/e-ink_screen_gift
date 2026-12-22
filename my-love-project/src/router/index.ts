import { createRouter, createWebHistory } from 'vue-router'
import Index from '@/pages/Index.vue'

const router = createRouter({
  history: createWebHistory(import.meta.env.BASE_URL),
  routes: [
    {
      path: '/',
      name: 'index',
      component: Index,
    },
    {
      path: '/little',
      name: 'little',
      component: () => import('@/pages/Little.vue'),
    },
    {
      path: '/about',
      name: 'about',
      component: () => import('@/pages/About.vue'),
    },
    {
      path: '/inkscreen',
      name: 'inkscreen',
      component: () => import('@/pages/Inkscreen.vue'),
      redirect: '/inkscreen/edit',   // 这里重定向到 edit
      children:[
        {
          path:"/inkscreen/edit",
          name:'inkscreen-edit',
          component: () =>import("@/components/Edit.vue")
        },{
          path:"/inkscreen/preview",
          name:'inkscreen-preview',
          component: () =>import("@/components/Preview.vue")
        }
      ]
    },
    {
      path: '/leaving',
      name: 'leaving',
      component: () => import('@/pages/Leaving.vue'),
    },
    {
      path: '/list',
      name: 'list',
      component: () => import('@/pages/List.vue'),
    }
  ],
})

export default router
