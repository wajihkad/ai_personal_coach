import AddTask from '../components/AddTask'
import ErrorMessage from '../components/ErrorMessage'
import TaskList from '../components/TaskList'
import { isDone } from '../tasks'
import type { Goal, Save } from '../types'
import { useTasks } from '../useTasks'

type Props = {
  goal: Goal
  goals: Goal[]
  version: number
  save: Save
}

function GoalPage({ goal, goals, version, save }: Props) {
  const { tasks, loading, failed } = useTasks(`goals/${goal.id}/tasks`, version)

  const left = tasks.filter((task) => !isDone(task))
  const done = tasks.filter(isDone)

  return (
    <>
      <header>
        <h1>{goal.domain}</h1>
        <p>{goal.description}</p>
      </header>

      {failed && <ErrorMessage text="Could not load the tasks. Is the API running?" />}
      {!loading && tasks.length === 0 && <p>No tasks for this goal yet.</p>}

      <TaskList title="To do" tasks={left} goals={goals} save={save} hide="goal" />
      <AddTask goalId={goal.id} goals={goals} save={save} />
      <TaskList title="Done" tasks={done} goals={goals} save={save} hide="goal" />
    </>
  )
}

export default GoalPage
