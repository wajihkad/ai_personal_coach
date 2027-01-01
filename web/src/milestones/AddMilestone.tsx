import { useState } from 'react'
import { createMilestone } from '../api'
import type { MilestoneDetails, Save } from '../types'
import MilestoneForm from './MilestoneForm'

type Props = {
  goalId: number
  save: Save
}

// A button that opens the form to add a mini goal.
function AddMilestone({ goalId, save }: Props) {
  const [open, setOpen] = useState(false)

  async function handleSubmit(details: MilestoneDetails) {
    const saved = await save(createMilestone(details))
    if (saved) setOpen(false)
  }

  if (!open) {
    return <button className="add" onClick={() => setOpen(true)}>+ Add a mini goal</button>
  }

  return (
    <MilestoneForm
      initial={{ goalId, description: '', dueOn: null }}
      onSubmit={handleSubmit}
      onCancel={() => setOpen(false)}
    />
  )
}

export default AddMilestone
