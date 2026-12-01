/* Developer Header
 * HE: מאגר העגלה (שלד): כרגע רק מספר הפריטים לתג שבכותרת; העגלה המלאה, בלי מחירים, נבנית במשימה 8.
 * HE: אין קריאות API עדיין; מקושר לכפתור העגלה בכותרת ולעמוד /cart.
 * EN: Cart store (skeleton): only the item count for the header badge for now; the full cart, with no
 * EN: prices, is built in Task 8. No API calls yet; linked to the header cart button and /cart.
 */
import { defineStore } from 'pinia'
import { ref } from 'vue'

export const useCartStore = defineStore('cart', () => {
  const itemCount = ref(0)
  return { itemCount }
})
