export type Action = {
  id: number
  domain: string
  description: string
  durationMinutes: number
  status: 'pending' | 'done'
}