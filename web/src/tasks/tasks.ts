import type { Task } from '../types'

export function isDone(task: Task): boolean {
  return task.completedAt !== null
}

export function totalMinutes(tasks: Task[]): number {
  return tasks.reduce((total, task) => total + task.durationMinutes, 0)
}

// Puts the finished tasks in one list per day: '2026-12-28' -> [task, task].
// The days stay in the order of the tasks.
export function groupByDayDone(tasks: Task[]): Map<string, Task[]> {
  const days = new Map<string, Task[]>()

  for (const task of tasks) {
    if (task.completedAt === null) continue
    const day = task.completedAt.slice(0, 10) // 2026-12-28T18:30:00 -> 2026-12-28
    const tasksOfDay = days.get(day) ?? []
    days.set(day, [...tasksOfDay, task])
  }

  return days
}
