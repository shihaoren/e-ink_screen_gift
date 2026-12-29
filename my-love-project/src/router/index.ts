import { createRouter, createWebHistory } from 'vue-router'
import Index from '@/pages/Index.vue'

const router = createRouter({
  history: createWebHistory(import.meta.env.BASE_URL),
  scrollBehavior(to, from, saved) {
    if (saved) return saved
    if (to.name === 'inkscreen-wifi') return { el: '#wifi-card', top: 80 }
    if (from.name === 'inkscreen-wifi' && to.name === 'inkscreen-edit') return false
    if (to.name === 'inkscreen-preview' || from.name === 'inkscreen-preview' && to.name === 'inkscreen-edit') {
      return { el: '.gift-page', top: 70 }
    }
    return { top: 0 }
  },
  routes: [
    {
      path: '/',
      name: 'index',
      component: Index,
    },
    {
      path: '/little',
      name: 'little',
      meta: { title: '点点滴滴' },
      component: () => import('@/pages/Little.vue'),
    },
    {
      path: '/about',
      name: 'about',
      meta: { title: '关于我们' },
      component: () => import('@/pages/About.vue'),
    },
    {
      path: '/inkscreen',
      name: 'inkscreen',
      component: () => import('@/pages/Inkscreen.vue'),
      redirect: '/inkscreen/edit',
      children: [
        {
          path: 'edit',
          name: 'inkscreen-edit',
          meta: { title: '礼物' },
          component: () => import('@/components/Edit.vue'),
        },
        {
          path: 'preview',
          name: 'inkscreen-preview',
          meta: { title: '礼物预览' },
          component: () => import('@/components/Preview.vue'),
        },
        {
          path: 'wifi',
          alias: '/wifi',
          name: 'inkscreen-wifi',
          meta: { title: '相框配网' },
          component: () => import('@/components/Edit.vue'),
        },
      ],
    },
    {
      path: '/leaving',
      name: 'leaving',
      meta: { title: '留言板' },
      component: () => import('@/pages/Leaving.vue'),
    },
    {
      path: '/list',
      name: 'list',
      meta: { title: 'Love List' },
      component: () => import('@/pages/List.vue'),
    }
  ],
})

router.afterEach(to => {
  const title = to.meta.title
  document.title = title ? title + ' · duduのlove v5.2.0' : 'duduのlove v5.2.0'
})

export default router
