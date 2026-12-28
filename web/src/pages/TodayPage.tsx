import AddTask from '../components/AddTask'
import ErrorMessage from '../components/ErrorMessage'
import Progress from '../components/Progress'
import TaskList from '../components/TaskList'
import { formatLongDay, toDay } from '../dates'
import type { Goal, Save, Task } from '../types'

type Props = {
  tasks: Task[]
  loading: boolean
  failed: boolean
  goals: Goal[]
  save: Save
}

function TodayPage({ tasks, loading, failed, goals, save }: Props) {
  const today = toDay(new Date())
  const late: Task[] = []
  const planned: Task[] = []

  for (const task of tasks) {
    const isLate = task.plannedFor !== null && task.plannedFor < today
    if (isLate) late.push(task)
    else planned.push(task)
  }

  return (
    <>
      <header>
        <h1>Today</h1>
        <p>{formatLongDay(today)}</p>
      </header>

      {failed && <ErrorMessage text="Could not load your tasks. Is the API running?" />}
      {!loading && tasks.length === 0 && (
        <p>Nothing planned. Tell the coach how much time you have, or add a task.</p>
      )}
      {tasks.length > 0 && <Progress tasks={tasks} />}

      <TaskList title="From earlier days" tasks={late} goals={goals} save={save} />
      <TaskList title="Planned" tasks={planned} goals={goals} save={save} />

      {goals.length > 0 && <AddTask goalId={goals[0].id} goals={goals} save={save} />}
    </>
  )
}

export default TodayPage
