export type Goal = {
  id: number
  domain: string
  description: string
}

export type Task = {
  id: number
  domain: string
  description: string
  durationMinutes: number
  plannedFor: string | null
  completedAt: string | null // null = not done yet
}
