import type { Action } from './types'

// Vite forwards /api/... to the Python API (see vite.config.ts).

export async function fetchToday(): Promise<Action[]> {
  const response = await fetch('/api/today')
  if (!response.ok) throw new Error(`GET /today failed: ${response.status}`)
  return response.json()
}

export async function updateStatus(id: number, status: Action['status']): Promise<Action> {
  const response = await fetch(`/api/actions/${id}`, {
    method: 'PATCH',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ status }),
  })
  if (!response.ok) throw new Error(`PATCH /actions/${id} failed: ${response.status}`)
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
