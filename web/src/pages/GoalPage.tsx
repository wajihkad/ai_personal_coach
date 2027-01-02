import GoalHeader from '../goals/GoalHeader'
import AddMilestone from '../milestones/AddMilestone'
import MilestoneList from '../milestones/MilestoneList'
import AddRoutine from '../routines/AddRoutine'
import AddTask from '../tasks/AddTask'
import ErrorMessage from '../shared/ErrorMessage'
import RoutineList from '../routines/RoutineList'
import TaskList from '../tasks/TaskList'
import { isDone } from '../tasks/tasks'
import type { Goal, Save } from '../types'
import { useMilestones, useRoutines, useTasks } from '../useList'

type Props = {
  goal: Goal
  goals: Goal[]
  version: number
  save: Save
  onDeleted: () => void
}

function GoalPage({ goal, goals, version, save, onDeleted }: Props) {
  const { tasks, loading, failed } = useTasks(`goals/${goal.id}/tasks`, version)
  const { routines, failed: routinesFailed } = useRoutines(goal.id, version)
  const {
    milestones,
    loading: milestonesLoading,
    failed: milestonesFailed,
  } = useMilestones(goal.id, version)

  const left = tasks.filter((task) => !isDone(task))
  const done = tasks.filter(isDone)

  return (
    <>
      <GoalHeader goal={goal} save={save} onDeleted={onDeleted} />

      {milestonesFailed && (
        <ErrorMessage text="Could not load the mini goals. Is the API running?" />
      )}
      {!milestonesLoading && milestones.length === 0 && (
        <p>No mini goals yet. What is the first real result you want to reach?</p>
      )}
      <MilestoneList milestones={milestones} save={save} />
      <AddMilestone goalId={goal.id} save={save} />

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
