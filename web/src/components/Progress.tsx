import { isDone, totalMinutes } from '../tasks'
import type { Task } from '../types'

function Progress({ tasks }: { tasks: Task[] }) {
  const done = totalMinutes(tasks.filter(isDone))
  const total = totalMinutes(tasks)

  return (
    <label className="progress">
      {done} of {total} min done
      <progress value={done} max={total} />
    </label>
  )
}

export default Progress
