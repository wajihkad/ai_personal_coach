import type { Task } from '../types'
import TaskItem from './TaskItem'

type Props = {
  title: string
  tasks: Task[]
  onToggle: (task: Task) => void
}

function TaskList({ title, tasks, onToggle }: Props) {
  const doneCount = tasks.filter((task) => task.completedAt !== null).length

  return (
    <section>
      <h2>{title}</h2>
      {tasks.length === 0 ? (
        <p>Nothing to do.</p>
      ) : (
        <>
          <ul>
            {tasks.map((task) => (
              <TaskItem key={task.id} task={task} onToggle={onToggle} />
            ))}
          </ul>
          <p>{doneCount} of {tasks.length} done</p>
        </>
      )}
    </section>
  )
}

export default TaskList
