import AddRoutine from '../components/AddRoutine'
import AddTask from '../components/AddTask'
import ErrorMessage from '../components/ErrorMessage'
import RoutineList from '../components/RoutineList'
import TaskList from '../components/TaskList'
import { isDone } from '../tasks'
import type { Goal, Save } from '../types'
import { useRoutines, useTasks } from '../useList'

type Props = {
  goal: Goal
  goals: Goal[]
  version: number
  save: Save
}

function GoalPage({ goal, goals, version, save }: Props) {
  const { tasks, loading, failed } = useTasks(`goals/${goal.id}/tasks`, version)
  const { routines, failed: routinesFailed } = useRoutines(goal.id, version)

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

      {routinesFailed && <ErrorMessage text="Could not load the routines. Is the API running?" />}
      <RoutineList routines={routines} goals={goals} save={save} />
      <AddRoutine goalId={goal.id} goals={goals} save={save} />

      <TaskList title="Done" tasks={done} goals={goals} save={save} hide="goal" />
    </>
  )
}

export default GoalPage
