import { useState, type FormEvent } from 'react'
import { createGoal } from '../api'
import type { GoalDetails, Save } from '../types'

type Props = {
  save: Save
}

const EMPTY_GOAL: GoalDetails = { domain: '', description: '' }

// A button that opens the form to add a goal.
function AddGoal({ save }: Props) {
  const [open, setOpen] = useState(false)
  const [details, setDetails] = useState(EMPTY_GOAL)

  function close() {
    setOpen(false)
    setDetails(EMPTY_GOAL)
  }

  async function handleSubmit(event: FormEvent) {
    event.preventDefault()
    const saved = await save(createGoal(details))
    if (saved) close()
  }

  if (!open) {
    return <button onClick={() => setOpen(true)}>+ Add a goal</button>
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
        <button type="button" onClick={close}>Cancel</button>
      </div>
    </form>
  )
}

export default AddGoal
