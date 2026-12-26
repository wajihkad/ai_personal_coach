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
