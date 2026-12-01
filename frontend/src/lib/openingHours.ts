/* Developer Header
 * HE: עיצוב שעות הפתיחה לתצוגה בעברית: ימים רצופים עם אותן שעות מאוחדים לשורה אחת ("א'–ה'").
 * HE: משמש את התחתית (AppFooter); הנתונים מגיעים מ-GET /api/store.
 * EN: Formats opening hours for Hebrew display: consecutive days with the same hours share one line
 * EN: ("א'–ה'"). Used by the footer (AppFooter); the data comes from GET /api/store.
 */
import type { StoreInfo, Weekday } from '../api/public'

const DAY_LABELS: Record<Weekday, string> = {
  sun: "א'",
  mon: "ב'",
  tue: "ג'",
  wed: "ד'",
  thu: "ה'",
  fri: "ו'",
  sat: 'שבת',
}

export const CLOSED = 'סגור'

export interface HoursLine {
  days: string
  hours: string
}

export function formatOpeningHours(openingHours: StoreInfo['opening_hours']): HoursLine[] {
  const lines: { from: Weekday; to: Weekday; hours: string }[] = []
  for (const { day, ranges } of openingHours) {
    const hours = ranges.length ? ranges.map((r) => `${r.open}–${r.close}`).join(', ') : CLOSED
    const last = lines.at(-1)
    if (last && last.hours === hours) last.to = day
    else lines.push({ from: day, to: day, hours })
  }
  return lines.map(({ from, to, hours }) => ({
    days: from === to ? DAY_LABELS[from] : `${DAY_LABELS[from]}–${DAY_LABELS[to]}`,
    hours,
  }))
}
