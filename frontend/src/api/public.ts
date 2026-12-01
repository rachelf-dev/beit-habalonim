/* Developer Header
 * HE: קריאות ה-API הציבוריות של עמוד הבית: רשימת הקטגוריות, פרטי החנות ושליחת משוב מהבועה.
 * HE: GET /api/categories, GET /api/store, POST /api/feedback.
 * EN: Public API calls for the home page: the category list, store details and sending feedback
 * EN: from the bubble. GET /api/categories, GET /api/store, POST /api/feedback.
 */
import { apiRequest } from './client'

export interface Category {
  id: number
  name: string
  image_url: string | null
}

export type Weekday = 'sun' | 'mon' | 'tue' | 'wed' | 'thu' | 'fri' | 'sat'

export interface TimeRange {
  open: string
  close: string
}

export interface StoreInfo {
  name: string
  phone: string
  address: string
  opening_hours: { day: Weekday; ranges: TimeRange[] }[]
}

export interface FeedbackIn {
  message: string
  contact: string | null
  page: string
}

export const publicApi = {
  categories: () => apiRequest<Category[]>('GET', '/api/categories'),
  store: () => apiRequest<StoreInfo>('GET', '/api/store'),
  sendFeedback: (body: FeedbackIn) =>
    apiRequest<{ message: string }>('POST', '/api/feedback', body),
}
