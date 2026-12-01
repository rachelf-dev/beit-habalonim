/* Developer Header
 * HE: קריאות ה-API של הקטלוג: רשימת מוצרים עם חיפוש וסינון, פרטי מוצר וחישוב מחיר בשרת לבחירה.
 * HE: GET /api/products, GET /api/products/{id}, POST /api/products/{id}/quote. סכומים מגיעים כמחרוזות.
 * EN: Catalog API calls: the product list with search and filters, product detail, and the server
 * EN: price quote for a selection. GET /api/products, GET /api/products/{id},
 * EN: POST /api/products/{id}/quote. Amounts arrive as decimal strings.
 */
import { apiRequest } from './client'

export interface ProductCard {
  id: number
  name: string
  category_id: number
  image_url: string | null
  from_price: string
  in_stock: boolean
  has_options: boolean
}

export interface ProductOption {
  id: number
  value: string
  price_delta: string
}

export interface OptionGroup {
  id: number
  name: string
  is_required: boolean
  options: ProductOption[]
}

export interface ProductDetail {
  id: number
  name: string
  description: string
  category_id: number
  category_name: string
  base_price: string
  from_price: string
  in_stock: boolean
  allows_custom_text: boolean
  max_text_words: number | null
  images: string[]
  option_groups: OptionGroup[]
}

export interface ProductFilters {
  q?: string
  categoryId?: number
  /** A decimal string such as "100", sent as is. */
  maxPrice?: string
}

export interface QuoteIn {
  option_ids: number[]
  custom_text: string | null
  quantity: number
}

export interface Quote {
  unit_price: string
  quantity: number
  line_total: string
  option_ids: number[]
  custom_text: string | null
}

/** Same limit as MAX_QUANTITY in app/domain/pricing.py. */
export const MAX_QUANTITY = 99

function productsPath(filters: ProductFilters): string {
  const params = new URLSearchParams()
  if (filters.q?.trim()) params.set('q', filters.q.trim())
  if (filters.categoryId) params.set('category_id', String(filters.categoryId))
  if (filters.maxPrice) params.set('max_price', filters.maxPrice)
  const query = params.toString()
  return query ? `/api/products?${query}` : '/api/products'
}

export const catalogApi = {
  products: (filters: ProductFilters = {}) =>
    apiRequest<ProductCard[]>('GET', productsPath(filters)),
  product: (id: number) => apiRequest<ProductDetail>('GET', `/api/products/${id}`),
  quote: (id: number, body: QuoteIn) =>
    apiRequest<Quote>('POST', `/api/products/${id}/quote`, body),
}
