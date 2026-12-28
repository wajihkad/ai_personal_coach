export type Goal = {
  id: number
  domain: string
  description: string
  tasksLeft: number
}

// What the user can write in a task.
export type TaskDetails = {
  goalId: number
  description: string
  durationMinutes: number
  plannedFor: string | null // a day such as 2026-12-28, null = some day
}

export type Task = TaskDetails & {
  id: number
  domain: string
  completedAt: string | null // null = not done yet
}

export type Page = { name: 'today' } | { name: 'history' } | { name: 'goal'; goalId: number }

// The type of save() in App.tsx.
export type Save = (request: Promise<unknown>) => Promise<boolean>
