/* Developer Header
 * HE: הגדרת הנתיבים של האתר: עמוד הבית, קטלוג לפי קטגוריה וחיפוש, עמוד מוצר, ועמודים זמניים ("בקרוב")
 * HE: לעגלה, למדיניות הפרטיות ולתקנון עד שייבנו (משימות 8 ו-12), ועמוד "לא נמצא". אין קריאות API.
 * EN: Site routes: the home page, the catalog by category and search, the product page, plus temporary
 * EN: "coming soon" pages for cart, privacy policy and terms until they are built (Tasks 8 and 12),
 * EN: and a "not found" page. No API calls.
 */
import { createRouter, createWebHistory } from 'vue-router'

import HomePage from '../pages/HomePage.vue'

const PlaceholderPage = () => import('../pages/PlaceholderPage.vue')
const CatalogPage = () => import('../pages/CatalogPage.vue')
const ProductPage = () => import('../pages/ProductPage.vue')

export const routes = [
  { path: '/', name: 'home', component: HomePage, meta: { title: '' } },
  {
    path: '/category/:id(\\d+)',
    name: 'category',
    component: CatalogPage,
    meta: { title: 'קטגוריה' },
  },
  { path: '/search', name: 'search', component: CatalogPage, meta: { title: 'חיפוש מוצרים' } },
  {
    path: '/product/:id(\\d+)',
    name: 'product',
    component: ProductPage,
    meta: { title: 'מוצר' },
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
  scrollBehavior: (to, from) => {
    // Changing a catalog filter keeps the scroll position; a new page starts at the top.
    if (to.name === from.name && to.path === from.path) return false
    return { top: 0 }
  },
})

router.afterEach((to, from) => {
  // A query-only change (catalog filters) keeps the title the page set for itself.
  if (from.matched.length && to.name === from.name && to.path === from.path) return
  const title = typeof to.meta.title === 'string' ? to.meta.title : ''
  document.title = title ? `${title} | בית הבלונים` : 'בית הבלונים'
})

export default router
