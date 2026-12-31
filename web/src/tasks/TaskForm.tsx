import { useState, type FormEvent } from 'react'
import type { Goal, TaskDetails } from '../types'
import CommonFields from '../shared/CommonFields'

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
      <CommonFields
        label="Task"
        placeholder="Play one slow game"
        details={details}
        goals={goals}
        onChange={change}
      />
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
