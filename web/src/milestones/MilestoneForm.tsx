import { useState, type FormEvent } from 'react'
import type { MilestoneDetails } from '../types'

type Props = {
  initial: MilestoneDetails
  onSubmit: (details: MilestoneDetails) => void
  onCancel: () => void
  onDelete?: () => void // only for a mini goal that already exists
}

// The same form adds a mini goal and changes one.
function MilestoneForm({ initial, onSubmit, onCancel, onDelete }: Props) {
  const [details, setDetails] = useState(initial)

  function handleSubmit(event: FormEvent) {
    event.preventDefault()
    onSubmit(details)
  }

  return (
    <form className="task-form" onSubmit={handleSubmit}>
      <label className="wide">
        Mini goal: a real result, not a task
        <input
          autoFocus
          required
          pattern=".*\S.*"
          title="Write the result you want to reach"
          placeholder="Play one song from start to finish"
          value={details.description}
          onChange={(event) => setDetails({ ...details, description: event.target.value })}
        />
      </label>
      <label>
        Reach it by (optional)
        <input
          type="date"
          value={details.dueOn ?? ''}
          onChange={(event) => setDetails({ ...details, dueOn: event.target.value || null })}
        />
      </label>
      <div className="buttons wide">
        <button className="primary">Save</button>
        <button type="button" onClick={onCancel}>Cancel</button>
        {onDelete && (
          <button type="button" className="delete" onClick={onDelete}>Delete mini goal</button>
        )}
      </div>
    </form>
  )
}

export default MilestoneForm
