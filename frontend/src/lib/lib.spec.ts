/* Developer Header
 * HE: בדיקות לפונקציות העזר: זיהוי "טלפון או מייל" כמו בשרת, קוד בן 6 ספרות, שעות פתיחה ובדיקות טופס
 * HE: המשוב, וכן שערכי העיצוב שנדרשו נמצאים בקובץ הטוקנים. אין קריאות API.
 * EN: Tests for the helpers: "phone or email" detection as on the server, the 6-digit code, opening
 * EN: hours and the feedback form checks, plus the required design values in the tokens file.
 * EN: No API calls.
 */
import { describe, expect, it } from 'vitest'

import tokens from '../styles/tokens.scss?inline'
import { INVALID_CONTACT, INVALID_MESSAGE, contactError, messageError } from './feedback'
import { identifierType, isValidCode } from './identifier'
import { CLOSED, formatOpeningHours } from './openingHours'

describe('identifierType (mirrors app/auth/identifiers.py)', () => {
  it.each([
    '0541234567',
    '054-123 4567',
    '054-1234567',
    '+972541234567',
    '+972 54-123-4567',
    '972541234567',
    '00972541234567',
    '+972 054 1234567',
    '541234567',
    ' (054) 123.4567 ',
  ])('accepts the Israeli mobile %s', (value) => {
    expect(identifierType(value)).toBe('phone')
  })

  it.each(['Dana.Levi@Example.COM', 'a@b.co', ' x+tag@mail.example.org '])(
    'accepts the email %s',
    (value) => {
      expect(identifierType(value)).toBe('email')
    },
  )

  it.each([
    '',
    '   ',
    '03-1234567', // landline
    '054123456', // too short
    '05412345678', // too long
    '+1 202 555 0100',
    'a@b',
    '@example.com',
    'name@',
    'two@@example.com',
    'hello',
    `${'a'.repeat(250)}@example.com`,
  ])('rejects %s', (value) => {
    expect(identifierType(value)).toBeNull()
  })
})

describe('isValidCode', () => {
  it('accepts exactly 6 digits', () => {
    expect(isValidCode('123456')).toBe(true)
    expect(isValidCode(' 012345 ')).toBe(true)
  })

  it.each(['', '12345', '1234567', '12a456', '١٢٣٤٥٦'])('rejects %s', (value) => {
    expect(isValidCode(value)).toBe(false)
  })
})

describe('formatOpeningHours', () => {
  it('merges consecutive days with the same hours', () => {
    const open = [{ open: '09:00', close: '19:00' }]
    const lines = formatOpeningHours([
      { day: 'sun', ranges: open },
      { day: 'mon', ranges: open },
      { day: 'tue', ranges: open },
      { day: 'wed', ranges: open },
      { day: 'thu', ranges: open },
      {
        day: 'fri',
        ranges: [
          { open: '08:30', close: '13:30' },
          { open: '17:00', close: '19:00' },
        ],
      },
      { day: 'sat', ranges: [] },
    ])
    expect(lines).toEqual([
      { days: "א'–ה'", hours: '09:00–19:00' },
      { days: "ו'", hours: '08:30–13:30, 17:00–19:00' },
      { days: 'שבת', hours: CLOSED },
    ])
  })
})

describe('feedback form checks (mirror app/api/feedback.py)', () => {
  it('requires 2 to 1000 characters, not counting extra spaces', () => {
    expect(messageError('  א  ')).toBe(INVALID_MESSAGE)
    expect(messageError('אב')).toBe('')
    expect(messageError('א'.repeat(1000))).toBe('')
    expect(messageError('א'.repeat(1001))).toBe(INVALID_MESSAGE)
    expect(messageError(`${'א'.repeat(999)}      `)).toBe('')
  })

  it('accepts an empty contact or a valid phone or email', () => {
    expect(contactError('')).toBe('')
    expect(contactError('054-1234567')).toBe('')
    expect(contactError('a@example.com')).toBe('')
    expect(contactError('03-1234567')).toBe(INVALID_CONTACT)
  })
})

describe('design tokens', () => {
  it.each([
    ['--color-page-bg', '#fffbf7'],
    ['--color-action-primary', '#c93f5b'],
    ['--color-out-of-stock-text', '#5f6170'],
  ])('%s is %s', (name, value) => {
    expect(tokens).toMatch(new RegExp(`${name}:\\s*${value};`, 'i'))
  })
})
