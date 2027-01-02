import { useState } from 'react'
import { deleteGoal, updateGoal } from '../api'
import type { Goal, GoalDetails, Save } from '../types'
import GoalForm from './GoalForm'

type Props = {
  goal: Goal
  save: Save
  onDeleted: () => void
}

// The top of the goal page: the goal, or a form while the user edits it.
function GoalHeader({ goal, save, onDeleted }: Props) {
  const [editing, setEditing] = useState(false)

  async function handleSubmit(details: GoalDetails) {
    const saved = await save(updateGoal(goal.id, details))
    if (saved) setEditing(false)
  }

  async function handleDelete() {
    const confirmed = window.confirm(
      `Delete the goal ${goal.domain}? Its tasks, routines, mini goals and history ` +
        'are deleted too. You cannot undo this.',
    )
    if (!confirmed) return
    const deleted = await save(deleteGoal(goal.id))
    if (deleted) onDeleted()
  }

  if (editing) {
    return (
      <GoalForm
        initial={goal}
        onSubmit={handleSubmit}
        onCancel={() => setEditing(false)}
        onDelete={handleDelete}
      />
    )
  }

  return (
    <header className="goal-header">
      <div>
        <h1>{goal.domain}</h1>
        <p>{goal.description}</p>
      </div>
      <button
        className="edit"
        aria-label={`Edit the goal ${goal.domain}`}
        onClick={() => setEditing(true)}
      >
        Edit
      </button>
    </header>
  )
}

export default GoalHeader
