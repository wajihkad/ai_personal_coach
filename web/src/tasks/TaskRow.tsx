import { formatDay, toDay } from '../shared/dates'
import { goalColor } from '../shared/goalColor'
import { isDone } from './tasks'
import type { Task } from '../types'

type Props = {
  task: Task
  hide?: 'day' | 'goal' // what the page already says in a title
  onToggle: () => void
  onEdit: () => void
}

function TaskRow({ task, hide, onToggle, onEdit }: Props) {
  const done = isDone(task)

  return (
    <div className={done ? 'task done' : 'task'}>
      <label>
        <input type="checkbox" checked={done} onChange={onToggle} />
        <span className="description">{task.description}</span>
        {task.routineId !== null && <span className="tag">Routine</span>}
      </label>

      {hide !== 'day' && <span className="day">{dayLabel(task)}</span>}

      {hide !== 'goal' && (
        <span className="goal">
          <span className="dot" style={{ background: goalColor(task.goalId) }} />
          {task.domain}
        </span>
      )}

      <span className="minutes">{task.durationMinutes} min</span>

      <button className="edit" aria-label={`Edit ${task.description}`} onClick={onEdit}>
        Edit
      </button>
    </div>
  )
}

// The day it was done, or the day it is planned. Nothing if it is today.
function dayLabel(task: Task): string {
  const day = task.completedAt ? task.completedAt.slice(0, 10) : task.plannedFor

  if (day === null) return 'Some day'
  if (day === toDay(new Date())) return ''
  return formatDay(day, { day: 'numeric', month: 'short' })
}

export default TaskRow
