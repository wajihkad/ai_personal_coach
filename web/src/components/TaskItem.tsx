import type { Task } from '../types'

function TaskItem({ task, onToggle }: { task: Task; onToggle: (task: Task) => void }) {
  const done = task.completedAt !== null

  return (
    <li className={done ? 'done' : ''}>
      <input
        type="checkbox"
        aria-label={task.description}
        checked={done}
        onChange={() => onToggle(task)}
      />
      <span className="domain">{task.domain}</span>
      <span className="description">{task.description}</span>
      <span>{task.durationMinutes} min</span>
    </li>
  )
}

export default TaskItem
