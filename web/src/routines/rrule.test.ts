import { expect, test } from 'vitest'
import { DEFAULT_RULE, describeRrule, readRrule, toRrule } from './rrule'

test.each([
  'FREQ=DAILY',
  'FREQ=DAILY;INTERVAL=3',
  'FREQ=WEEKLY;BYDAY=MO',
  'FREQ=WEEKLY;INTERVAL=2;BYDAY=MO,WE',
  'FREQ=MONTHLY;BYMONTHDAY=15',
])('%s is the same after the form reads and writes it', (rrule) => {
  const rule = readRrule(rrule)
  expect(rule).not.toBeNull()
  expect(toRrule(rule!)).toBe(rrule)
})

test('reads each part of a rule', () => {
  expect(readRrule('FREQ=WEEKLY;INTERVAL=2;BYDAY=MO,WE')).toEqual({
    ...DEFAULT_RULE,
    frequency: 'WEEKLY',
    interval: 2,
    weekdays: ['MO', 'WE'],
  })
})

test('the parts can come in any order', () => {
  const rule = readRrule('BYDAY=MO,WE;INTERVAL=2;FREQ=WEEKLY')
  expect(rule).toEqual(readRrule('FREQ=WEEKLY;INTERVAL=2;BYDAY=MO,WE'))
})

test('INTERVAL=1 means the same as no interval', () => {
  expect(describeRrule('FREQ=WEEKLY;INTERVAL=1;BYDAY=MO')).toBe('Every week: Mon')
})

// Without null, the form would show another rule, and saving would lose the real one.
test.each([
  'FREQ=YEARLY',
  'FREQ=DAILY;COUNT=10',
  'FREQ=WEEKLY;BYDAY=1MO',
  'FREQ=MONTHLY;BYDAY=-1FR', // the last Friday of the month
  'FREQ=MONTHLY;BYMONTHDAY=-1', // the last day of the month
])('%s is too special for the form', (rrule) => {
  expect(readRrule(rrule)).toBeNull()
})

test.each([
  ['FREQ=DAILY', 'Every day'],
  ['FREQ=DAILY;INTERVAL=3', 'Every 3 days'],
  ['FREQ=WEEKLY;INTERVAL=2;BYDAY=WE,MO', 'Every 2 weeks: Mon, Wed'],
  ['FREQ=MONTHLY;BYMONTHDAY=15', 'Every month, on day 15'],
])('describes %s as "%s"', (rrule, text) => {
  expect(describeRrule(rrule)).toBe(text)
})

test('a rule that is too special is shown as it is', () => {
  expect(describeRrule('FREQ=YEARLY')).toBe('FREQ=YEARLY')
})
