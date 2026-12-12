import { createRouter, createWebHistory } from 'vue-router'
import { api } from '../api'
import PublicView from '../views/PublicView.vue'
import LoginView from '../views/LoginView.vue'
import MonitorView from '../views/MonitorView.vue'

const routes = [
  { path: '/', name: 'publik', component: PublicView },
  { path: '/masuk', name: 'masuk', component: LoginView },
  {
    path: '/pemantauan',
    name: 'pemantauan',
    component: MonitorView,
    meta: { butuhAkses: true },
  },
  { path: '/:pathMatch(.*)*', redirect: '/' },
]

const router = createRouter({
  history: createWebHistory(),
  routes,
  scrollBehavior: () => ({ top: 0 }),
})

// Penjaga rute. Izin tetap diperiksa server pada setiap API dan media.
router.beforeEach(async (to) => {
  if (!to.meta.butuhAkses) return true
  try {
    const saya = await api.saya()
    if (saya.login && saya.petugas) return true
  } catch {
    /* anggap belum masuk */
  }
  return { name: 'masuk', query: { lanjut: to.fullPath } }
})

export default router
