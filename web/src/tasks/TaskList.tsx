import type { Goal, Save, Task } from '../types'
import TaskItem from './TaskItem'

type Props = {
  title: string
  tasks: Task[]
  goals: Goal[]
  save: Save
  hide?: 'day' | 'goal'
}

function TaskList({ title, tasks, goals, save, hide }: Props) {
  if (tasks.length === 0) return null

  return (
    <section>
      <h2>{title}</h2>
      <ul>
        {tasks.map((task) => (
          <TaskItem key={task.id} task={task} goals={goals} save={save} hide={hide} />
        ))}
      </ul>
    </section>
  )
}

export default TaskList
