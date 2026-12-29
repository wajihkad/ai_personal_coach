import { useState, type FormEvent } from 'react'
import type { Goal, RoutineDetails } from '../types'
import RepeatFields from './RepeatFields'

type Props = {
  initial: RoutineDetails
  goals: Goal[]
  onSubmit: (details: RoutineDetails) => void
  onCancel: () => void
  onDelete?: () => void // only for a routine that already exists
}

// The same form adds a routine and changes one. It works like TaskForm.
function RoutineForm({ initial, goals, onSubmit, onCancel, onDelete }: Props) {
  const [details, setDetails] = useState(initial)

  function change(changes: Partial<RoutineDetails>) {
    setDetails((current) => ({ ...current, ...changes }))
  }

  function handleSubmit(event: FormEvent) {
    event.preventDefault()
    onSubmit(details)
  }

  return (
    <form className="task-form" onSubmit={handleSubmit}>
      <label className="wide">
        Routine
        <input
          autoFocus
          required
          pattern=".*\S.*"
          title="Write what you want to do"
          placeholder="Practise scales"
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
        Starts on
        <input
          type="date"
          required
          value={details.startsOn}
          onChange={(event) => change({ startsOn: event.target.value })}
        />
      </label>
      <RepeatFields rrule={details.rrule} onChange={(rrule) => change({ rrule })} />
      <div className="buttons wide">
        <button className="primary">Save</button>
        <button type="button" onClick={onCancel}>Cancel</button>
        {onDelete && (
          <button type="button" className="delete" onClick={onDelete}>Delete routine</button>
        )}
      </div>
    </form>
  )
}

export default RoutineForm
