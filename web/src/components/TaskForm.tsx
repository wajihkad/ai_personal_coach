import { useState, type FormEvent } from 'react'
import type { Goal, TaskDetails } from '../types'

type Props = {
  initial: TaskDetails
  goals: Goal[]
  onSubmit: (details: TaskDetails) => void
  onCancel: () => void
  onDelete?: () => void // only for a single task that already exists
  fixedDay?: boolean // the routine chooses the day, not the user
}

// The same form adds a task and changes one.
function TaskForm({ initial, goals, onSubmit, onCancel, onDelete, fixedDay }: Props) {
  const [details, setDetails] = useState(initial)

  function change(changes: Partial<TaskDetails>) {
    setDetails((current) => ({ ...current, ...changes }))
  }

  function handleSubmit(event: FormEvent) {
    event.preventDefault()
    onSubmit(details)
  }

  return (
    <form className="task-form" onSubmit={handleSubmit}>
      <label className="wide">
        Task
        <input
          autoFocus
          required
          pattern=".*\S.*"
          title="Write what you want to do"
          placeholder="Play one slow game"
          value={details.description}
          onChange={(event) => change({ description: event.target.value })}
        />
      </label>
      <label>
        Goal
        <select
          value={details.goalId}
          onChange={(event) => change({ goalId: Number(event.target.value) })}
        >
          {goals.map((goal) => (
            <option key={goal.id} value={goal.id}>{goal.domain}</option>
          ))}
        </select>
      </label>
      <label>
        Minutes
        <input
          type="number"
          required
          min={5}
          value={details.durationMinutes || ''}
          onChange={(event) => change({ durationMinutes: Number(event.target.value) })}
        />
      </label>
      <label>
        {fixedDay ? 'Day (set by its routine)' : 'Day (empty for some day)'}
        <input
          type="date"
          disabled={fixedDay}
          value={details.plannedFor ?? ''}
          onChange={(event) => change({ plannedFor: event.target.value || null })}
        />
      </label>
      <div className="buttons wide">
        <button className="primary">Save</button>
        <button type="button" onClick={onCancel}>Cancel</button>
        {onDelete && (
          <button type="button" className="delete" onClick={onDelete}>Delete task</button>
        )}
      </div>
    </form>
  )
}

export default TaskForm
