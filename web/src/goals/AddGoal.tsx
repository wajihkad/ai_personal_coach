import { useState } from 'react'
import { createGoal } from '../api'
import type { GoalDetails, Save } from '../types'
import GoalForm from './GoalForm'

type Props = {
  save: Save
}

// A button that opens the form to add a goal.
function AddGoal({ save }: Props) {
  const [open, setOpen] = useState(false)

  async function handleSubmit(details: GoalDetails) {
    const saved = await save(createGoal(details))
    if (saved) setOpen(false)
  }

  if (!open) {
    return <button onClick={() => setOpen(true)}>+ Add a goal</button>
  }

  return (
    <GoalForm
      initial={{ domain: '', description: '' }}
      onSubmit={handleSubmit}
      onCancel={() => setOpen(false)}
    />
  )
}

export default AddGoal
