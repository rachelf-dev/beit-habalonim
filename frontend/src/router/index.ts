/* Developer Header
 * HE: הגדרת הנתיבים של האתר: עמוד הבית, ועמודים זמניים ("בקרוב") לקטגוריה, לעגלה, למדיניות הפרטיות
 * HE: ולתקנון עד שייבנו (משימות 7, 8 ו-12), ועמוד "לא נמצא". אין קריאות API.
 * EN: Site routes: the home page, plus temporary "coming soon" pages for category, cart, privacy
 * EN: policy and terms until they are built (Tasks 7, 8 and 12), and a "not found" page.
 * EN: No API calls.
 */
import { createRouter, createWebHistory } from 'vue-router'

import HomePage from '../pages/HomePage.vue'

const PlaceholderPage = () => import('../pages/PlaceholderPage.vue')

export const routes = [
  { path: '/', name: 'home', component: HomePage, meta: { title: '' } },
  {
    path: '/category/:id(\\d+)',
    name: 'category',
    component: PlaceholderPage,
    props: { title: 'קטגוריה', note: 'רשימת המוצרים בקטגוריה תהיה זמינה בקרוב.' },
    meta: { title: 'קטגוריה' },
  },
  {
    path: '/cart',
    name: 'cart',
    component: PlaceholderPage,
    props: { title: 'עגלת הקניות', note: 'העגלה תהיה זמינה בקרוב.' },
    meta: { title: 'עגלת קניות' },
  },
  {
    path: '/privacy',
    name: 'privacy',
    component: PlaceholderPage,
    props: { title: 'מדיניות פרטיות' },
    meta: { title: 'מדיניות פרטיות' },
  },
  {
    path: '/terms',
    name: 'terms',
    component: PlaceholderPage,
    props: { title: 'תקנון האתר' },
    meta: { title: 'תקנון' },
  },
  {
    path: '/:pathMatch(.*)*',
    name: 'not-found',
    component: PlaceholderPage,
    props: { title: 'העמוד לא נמצא', note: 'ייתכן שהקישור שגוי או שהעמוד הוסר.' },
    meta: { title: 'העמוד לא נמצא' },
  },
]

const router = createRouter({
  history: createWebHistory(),
  routes,
  scrollBehavior: () => ({ top: 0 }),
})

router.afterEach((to) => {
  const title = typeof to.meta.title === 'string' ? to.meta.title : ''
  document.title = title ? `${title} | בית הבלונים` : 'בית הבלונים'
})

export default router
