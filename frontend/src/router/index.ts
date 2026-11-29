/* Developer Header
 * HE: הגדרת הנתיבים של האתר; כרגע רק עמוד הבית.
 * HE: אין קריאות API; עמודים נוספים יתווספו במשימות הבאות.
 * EN: Site route definitions; currently only the home page.
 * EN: No API calls; more pages are added in later tasks.
 */
import { createRouter, createWebHistory } from 'vue-router'

import HomePage from '../pages/HomePage.vue'

export default createRouter({
  history: createWebHistory(),
  routes: [{ path: '/', name: 'home', component: HomePage }],
})
