import { formatDay, toDay, weekday } from '../shared/dates'
import { goalColor } from '../shared/goalColor'
import type { Task } from '../types'

type Props = {
  day: string
  tasks: Task[] // what was done on that day
  selected: boolean
  onSelect: () => void
}

const MAX_DOTS = 4

function CalendarDay({ day, tasks, selected, onSelect }: Props) {
  const isToday = day === toDay(new Date())
  const label = `${formatDay(day, { day: 'numeric', month: 'long' })}, ${tasks.length} done`

  return (
    <button
      className={isToday ? 'today' : undefined}
      style={{ gridColumn: weekday(day) }}
      disabled={tasks.length === 0}
      aria-pressed={selected}
      aria-label={label}
      onClick={onSelect}
    >
      {formatDay(day, { day: 'numeric' })}
      <span className="dots">
        {tasks.slice(0, MAX_DOTS).map((task) => (
          <span key={task.id} className="dot" style={{ background: goalColor(task.goalId) }} />
        ))}
      </span>
    </button>
  )
}

export default CalendarDay
