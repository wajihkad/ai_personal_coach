import { daysOfMonth, monthOf, toDay } from '../shared/dates'
import type { Task } from '../types'
import CalendarDay from './CalendarDay'

type Props = {
  month: Date
  tasksByDay: Map<string, Task[]>
  selectedDay: string | null
  onSelectDay: (day: string) => void
  onChangeMonth: (month: Date) => void
}

const WEEKDAYS = ['Mo', 'Tu', 'We', 'Th', 'Fr', 'Sa', 'Su']

function Calendar({ month, tasksByDay, selectedDay, onSelectDay, onChangeMonth }: Props) {
  const title = month.toLocaleDateString('en-GB', { month: 'long', year: 'numeric' })
  const days = daysOfMonth(month)
  const isCurrentMonth = days.includes(toDay(new Date()))

  return (
    <div className="calendar">
      <header>
        <button aria-label="Previous month" onClick={() => onChangeMonth(monthOf(month, -1))}>
          ‹
        </button>
        <h2>{title}</h2>
        <button
          aria-label="Next month"
          disabled={isCurrentMonth}
          onClick={() => onChangeMonth(monthOf(month, 1))}
        >
          ›
        </button>
      </header>

      <div className="days">
        {WEEKDAYS.map((name) => (
          <span key={name} className="weekday">{name}</span>
        ))}
        {days.map((day) => (
          <CalendarDay
            key={day}
            day={day}
            tasks={tasksByDay.get(day) ?? []}
            selected={day === selectedDay}
            onSelect={() => onSelectDay(day)}
          />
        ))}
      </div>
    </div>
  )
}

export default Calendar
