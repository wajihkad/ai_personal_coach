// A routine repeats with an RRULE, the standard of calendar apps. For example:
// FREQ=WEEKLY;INTERVAL=2;BYDAY=MO,WE   every 2 weeks, on Monday and Wednesday

export const WEEKDAYS = [
  { code: 'MO', name: 'Mon' },
  { code: 'TU', name: 'Tue' },
  { code: 'WE', name: 'Wed' },
  { code: 'TH', name: 'Thu' },
  { code: 'FR', name: 'Fri' },
  { code: 'SA', name: 'Sat' },
  { code: 'SU', name: 'Sun' },
]

export type Frequency = 'DAILY' | 'WEEKLY' | 'MONTHLY'

// The rules our form knows how to show.
export type SimpleRule = {
  frequency: Frequency
  interval: number // 2 = every 2 days, weeks or months
  weekdays: string[] // only for WEEKLY
  monthDay: number // only for MONTHLY
}

export const DEFAULT_RULE: SimpleRule = {
  frequency: 'WEEKLY',
  interval: 1,
  weekdays: ['MO'],
  monthDay: 1,
}

export function toRrule(rule: SimpleRule): string {
  let rrule = `FREQ=${rule.frequency}`
  if (rule.interval !== 1) rrule += `;INTERVAL=${rule.interval}`
  if (rule.frequency === 'WEEKLY') rrule += `;BYDAY=${rule.weekdays.join(',')}`
  if (rule.frequency === 'MONTHLY') rrule += `;BYMONTHDAY=${rule.monthDay}`
  return rrule
}

// The opposite of toRrule(). null if the rule is too special for the form, such as
// "the last Friday of the month".
export function readRrule(rrule: string): SimpleRule | null {
  const rule = { ...DEFAULT_RULE }

  for (const part of rrule.split(';')) {
    const [name, value] = part.split('=')
    if (name === 'FREQ') rule.frequency = value as Frequency
    if (name === 'INTERVAL') rule.interval = Number(value)
    if (name === 'BYDAY') rule.weekdays = value ? value.split(',') : []
    if (name === 'BYMONTHDAY') rule.monthDay = Number(value)
  }

  // If something was lost on the way, the form cannot show this rule.
  const sameParts = comparable(toRrule(rule)) === comparable(rrule)
  const knownFrequency = ['DAILY', 'WEEKLY', 'MONTHLY'].includes(rule.frequency)
  const knownDays = rule.weekdays.every((code) => WEEKDAYS.some((day) => day.code === code))
  const knownMonthDay = rule.monthDay >= 0
  return sameParts && knownFrequency && knownDays && knownMonthDay ? rule : null
}

// Every 2 weeks: Mon, Wed
export function describeRrule(rrule: string): string {
  const rule = readRrule(rrule)
  if (rule === null) return rrule

  if (rule.frequency === 'DAILY') return every(rule.interval, 'day')
  if (rule.frequency === 'MONTHLY') {
    return `${every(rule.interval, 'month')}, on day ${rule.monthDay}`
  }
  const days = WEEKDAYS.filter((day) => rule.weekdays.includes(day.code))
  return `${every(rule.interval, 'week')}: ${days.map((day) => day.name).join(', ')}`
}

function every(interval: number, unit: string): string {
  return interval === 1 ? `Every ${unit}` : `Every ${interval} ${unit}s`
}

// Two rules with the same meaning give the same text: the parts can come in any order,
// and INTERVAL=1 changes nothing.
function comparable(rrule: string): string {
  const parts = rrule.split(';').filter((part) => part !== 'INTERVAL=1')
  return parts.sort().join(';')
}
