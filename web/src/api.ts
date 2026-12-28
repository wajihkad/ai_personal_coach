import type { Goal, Task } from './types'

// Vite forwards /api/... to the Python API (see vite.config.ts).

export async function fetchGoals(): Promise<Goal[]> {
  const response = await fetch('/api/goals')
  if (!response.ok) throw new Error(`GET /goals failed: ${response.status}`)
  return response.json()
}

export async function fetchToday(): Promise<Task[]> {
  const response = await fetch('/api/tasks/today')
  if (!response.ok) throw new Error(`GET /tasks/today failed: ${response.status}`)
  return response.json()
}

export async function setTaskDone(id: number, done: boolean): Promise<Task> {
  const response = await fetch(`/api/tasks/${id}`, {
    method: 'PATCH',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ done }),
  })
  if (!response.ok) throw new Error(`PATCH /tasks/${id} failed: ${response.status}`)
  return response.json()
}

export async function sendMessage(message: string): Promise<string> {
  const response = await fetch('/api/chat', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ message }),
  }).catch(() => null) // the browser could not reach the server at all

  if (response?.status === 502) throw new Error('The AI service did not answer. Try again later.')
  if (response?.status === 503) throw new Error('OPENAI_API_KEY is missing in the .env file.')
  if (!response?.ok) throw new Error('Could not reach the coach. Is the API running?')

  const body: { reply: string } = await response.json()
  return body.reply
}
