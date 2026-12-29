import { useState } from 'react'
import { deleteRoutine, updateRoutine } from '../api'
import { describeRrule } from '../rrule'
import type { Goal, Routine, RoutineDetails, Save } from '../types'
import RoutineForm from './RoutineForm'

type Props = {
  routine: Routine
  goals: Goal[]
  save: Save
}

// One routine of a list: a row, or a form while the user edits it.
function RoutineItem({ routine, goals, save }: Props) {
  const [editing, setEditing] = useState(false)

  async function handleSubmit(details: RoutineDetails) {
    const saved = await save(updateRoutine(routine.id, details))
    if (saved) setEditing(false)
  }

  function handleDelete() {
    save(deleteRoutine(routine.id))
  }

  if (editing) {
    return (
      <li>
        <RoutineForm
          initial={routine}
          goals={goals}
          onSubmit={handleSubmit}
          onCancel={() => setEditing(false)}
          onDelete={handleDelete}
        />
      </li>
    )
  }

  return (
    <li className="routine">
      <span className="description">{routine.description}</span>
      <span className="day">{describeRrule(routine.rrule)}</span>
      <span className="minutes">{routine.durationMinutes} min</span>
      <button
        className="edit"
        aria-label={`Edit the routine ${routine.description}`}
        onClick={() => setEditing(true)}
      >
        Edit
      </button>
    </li>
  )
}

export default RoutineItem
