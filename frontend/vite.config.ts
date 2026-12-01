/* Developer Header
 * HE: הגדרות Vite ו-Vitest של צד הלקוח; מגדירות פרוקסי מ-/api אל השרת המקומי, ומהדרות את קובץ הטוקנים
 * HE: בבדיקות. מעבירות את /api אל http://localhost:8000.
 * EN: Vite and Vitest configuration for the client; proxies /api to the local server and compiles
 * EN: the tokens file in tests. Forwards /api to http://localhost:8000.
 */
import vue from '@vitejs/plugin-vue'
import { defineConfig } from 'vitest/config'

export default defineConfig({
  plugins: [vue()],
  server: {
    proxy: { '/api': 'http://localhost:8000' },
  },
  test: {
    environment: 'jsdom',
    // Compile the tokens file in tests, so a test can check the real CSS values.
    css: { include: [/tokens\.scss/] },
  },
})
