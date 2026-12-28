// A day is a text such as 2026-12-28, like in the API. Days in this format can be
// compared with < and >.

export function toDay(date: Date): string {
  // Swedish dates have this format. toISOString() would give the UTC day instead,
  // which can be the day before or after.
  return date.toLocaleDateString('sv-SE')
}

export function formatDay(day: string, options: Intl.DateTimeFormatOptions): string {
  return toDate(day).toLocaleDateString('en-GB', options)
}

// Monday 28 December
export function formatLongDay(day: string): string {
  return formatDay(day, { weekday: 'long', day: 'numeric', month: 'long' })
}

// 1 for Monday, 7 for Sunday.
export function weekday(day: string): number {
  return toDate(day).getDay() || 7 // getDay() gives 0 for Sunday
}

// A month is the Date of its first day. offset: 0 for the same month, 1 for the next, -1 for the previous.
export function monthOf(date: Date, offset = 0): Date {
  return new Date(date.getFullYear(), date.getMonth() + offset, 1)
}

export function daysOfMonth(month: Date): string[] {
  const days = []
  const date = new Date(month)
  while (date.getMonth() === month.getMonth()) {
    days.push(toDay(date))
    date.setDate(date.getDate() + 1)
  }
  return days
}

function toDate(day: string): Date {
  // Without the time, the browser would read the day as UTC.
  return new Date(`${day}T00:00`)
}
