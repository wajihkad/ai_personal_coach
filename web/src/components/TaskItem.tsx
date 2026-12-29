import { useState } from 'react'
import { deleteTask, setTaskDone, updateTask } from '../api'
import { isDone } from '../tasks'
import type { Goal, Save, Task, TaskDetails } from '../types'
import TaskForm from './TaskForm'
import TaskRow from './TaskRow'

type Props = {
  task: Task
  goals: Goal[]
  save: Save
  hide?: 'day' | 'goal'
}

// One task of a list: a row, or a form while the user edits it.
function TaskItem({ task, goals, save, hide }: Props) {
  const [editing, setEditing] = useState(false)
  const fromRoutine = task.routineId !== null

  function handleToggle() {
    save(setTaskDone(task.id, !isDone(task)))
  }

  async function handleSubmit(details: TaskDetails) {
    const saved = await save(updateTask(task.id, details))
    if (saved) setEditing(false)
  }

  function handleDelete() {
    save(deleteTask(task.id))
  }

  if (editing) {
    return (
      <li>
        <TaskForm
          initial={task}
          goals={goals}
          onSubmit={handleSubmit}
          onCancel={() => setEditing(false)}
          onDelete={fromRoutine ? undefined : handleDelete}
          fixedDay={fromRoutine}
        />
      </li>
    )
  }

  return (
    <li>
      <TaskRow task={task} hide={hide} onToggle={handleToggle} onEdit={() => setEditing(true)} />
    </li>
  )
}

export default TaskItem
