/* Developer Header
 * HE: נקודת הכניסה של אפליקציית Vue; טוענת את הגופן, הסגנונות, ה-Pinia וה-Router.
 * HE: אין לה קריאות API; הדפים מחוברים דרך ה-Router.
 * EN: Vue app entry point; loads the font, styles, Pinia and the router.
 * EN: It makes no API calls; pages are wired through the router.
 */
import '@fontsource/rubik/400.css'
import '@fontsource/rubik/500.css'
import '@fontsource/rubik/600.css'
import '@fontsource/rubik/700.css'
import { createPinia } from 'pinia'
import { createApp } from 'vue'

import App from './App.vue'
import router from './router'
import './styles/base.scss'

createApp(App).use(createPinia()).use(router).mount('#app')
