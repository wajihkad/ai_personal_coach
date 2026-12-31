import { useState } from 'react'
import { createTask } from '../api'
import { toDay } from '../shared/dates'
import type { Goal, Save, TaskDetails } from '../types'
import TaskForm from './TaskForm'

type Props = {
  goalId: number // the goal chosen when the form opens
  goals: Goal[]
  save: Save
}

// A button that opens the form to add a task.
function AddTask({ goalId, goals, save }: Props) {
  const [open, setOpen] = useState(false)

  async function handleSubmit(details: TaskDetails) {
    const saved = await save(createTask(details))
    if (saved) setOpen(false)
  }

  if (!open) {
    return <button className="add" onClick={() => setOpen(true)}>+ Add a task</button>
  }

  const emptyTask: TaskDetails = {
    goalId,
    description: '',
    durationMinutes: 20,
    plannedFor: toDay(new Date()),
  }

  return (
    <TaskForm
      initial={emptyTask}
      goals={goals}
      onSubmit={handleSubmit}
      onCancel={() => setOpen(false)}
    />
  )
}

export default AddTask
