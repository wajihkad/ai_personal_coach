import { useState } from 'react'
import { createRoutine } from '../api'
import { toDay } from '../shared/dates'
import { DEFAULT_RULE, toRrule } from './rrule'
import type { Goal, RoutineDetails, Save } from '../types'
import RoutineForm from './RoutineForm'

type Props = {
  goalId: number // the goal chosen when the form opens
  goals: Goal[]
  save: Save
}

// A button that opens the form to add a routine.
function AddRoutine({ goalId, goals, save }: Props) {
  const [open, setOpen] = useState(false)

  async function handleSubmit(details: RoutineDetails) {
    const saved = await save(createRoutine(details))
    if (saved) setOpen(false)
  }

  if (!open) {
    return <button className="add" onClick={() => setOpen(true)}>+ Add a routine</button>
  }

  const emptyRoutine: RoutineDetails = {
    goalId,
    description: '',
    durationMinutes: 20,
    rrule: toRrule(DEFAULT_RULE),
    startsOn: toDay(new Date()),
  }

  return (
    <RoutineForm
      initial={emptyRoutine}
      goals={goals}
      onSubmit={handleSubmit}
      onCancel={() => setOpen(false)}
    />
  )
}

export default AddRoutine
