import { useState, type FormEvent } from 'react'
import type { GoalDetails } from '../types'

type Props = {
  initial: GoalDetails
  onSubmit: (details: GoalDetails) => void
  onCancel: () => void
  onDelete?: () => void // only for a goal that already exists
}

// The same form adds a goal and changes one.
function GoalForm({ initial, onSubmit, onCancel, onDelete }: Props) {
  const [details, setDetails] = useState(initial)

  function handleSubmit(event: FormEvent) {
    event.preventDefault()
    onSubmit(details)
  }

  return (
    <form className="task-form goal-form" onSubmit={handleSubmit}>
      <label>
        Name
        <input
          autoFocus
          required
          pattern=".*\S.*"
          title="Write a short name"
          placeholder="Running"
          value={details.domain}
          onChange={(event) => setDetails({ ...details, domain: event.target.value })}
        />
      </label>
      <label>
        What you want to reach
        <input
          required
          pattern=".*\S.*"
          title="Write what you want to reach"
          placeholder="Run 10 km"
          value={details.description}
          onChange={(event) => setDetails({ ...details, description: event.target.value })}
        />
      </label>
      <div className="buttons">
        <button className="primary">Save</button>
        <button type="button" onClick={onCancel}>Cancel</button>
        {onDelete && (
          <button type="button" className="delete" onClick={onDelete}>Delete goal</button>
        )}
      </div>
    </form>
  )
}

export default GoalForm
