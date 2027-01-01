// What the user can write in a goal.
export type GoalDetails = {
  domain: string // its name on screen, such as "Guitar"
  description: string
}

export type Goal = GoalDetails & {
  id: number
  tasksLeft: number
}

// What a task and a routine have in common.
export type CommonDetails = {
  goalId: number
  description: string
  durationMinutes: number
}

// What the user can write in a task.
export type TaskDetails = CommonDetails & {
  plannedFor: string | null // a day such as 2026-12-28, null = some day
}

export type Task = TaskDetails & {
  id: number
  domain: string
  completedAt: string | null // null = not done yet
  routineId: number | null // null = a single task
}

// What the user can write in a routine.
export type RoutineDetails = CommonDetails & {
  rrule: string // when it happens, see rrule.ts
  startsOn: string // a day such as 2026-12-28
}

export type Routine = RoutineDetails & {
  id: number
}

// What the user can write in a mini goal: a real result to reach, on the way to a goal.
export type MilestoneDetails = {
  goalId: number
  description: string
  dueOn: string | null // the day to reach it by, null = no day
}

export type Milestone = MilestoneDetails & {
  id: number
  reachedOn: string | null // null = not reached yet
}

// One message of the conversation with the coach.
export type ChatMessage = {
  role: 'user' | 'assistant'
  content: string
}

export type Page = { name: 'today' } | { name: 'history' } | { name: 'goal'; goalId: number }

// The type of save() in App.tsx.
export type Save = (request: Promise<unknown>) => Promise<boolean>
