import { useState, type FormEvent } from 'react'
import type { Goal, RoutineDetails } from '../types'
import CommonFields from '../shared/CommonFields'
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
      <CommonFields
        label="Routine"
        placeholder="Practise scales"
        details={details}
        goals={goals}
        onChange={change}
      />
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
