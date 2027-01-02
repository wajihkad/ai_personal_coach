import type { ChatMessage, GoalDetails, MilestoneDetails, RoutineDetails, TaskDetails } from './types'

// The API answered, but it did not accept what we sent.
export class RefusedError extends Error {}

// Vite forwards /api/... to the Python API (see vite.config.ts).
function send(method: string, path: string, body?: unknown): Promise<Response> {
  return fetch(`/api/${path}`, {
    method,
    headers: { 'Content-Type': 'application/json' },
    body: body === undefined ? undefined : JSON.stringify(body),
  })
}

// Sends a request, and throws an error if it did not work.
async function request(method: string, path: string, body?: unknown): Promise<Response> {
  const response = await send(method, path, body)
  if (response.status === 409 || response.status === 422) throw new RefusedError()
  if (!response.ok) throw new Error(`${method} /${path} failed: ${response.status}`)
  return response
}

// path: tasks/today, tasks/completed?from=...&to=..., goals/1/tasks, goals/1/routines...
export async function fetchList<Item>(path: string): Promise<Item[]> {
  return (await request('GET', path)).json()
}

export function createGoal(details: GoalDetails) {
  return request('POST', 'goals', details)
}

export function updateGoal(id: number, details: GoalDetails) {
  return request('PUT', `goals/${id}`, details)
}

export function deleteGoal(id: number) {
  return request('DELETE', `goals/${id}`)
}

export function createTask(details: TaskDetails) {
  return request('POST', 'tasks', details)
}

export function updateTask(id: number, details: TaskDetails) {
  return request('PUT', `tasks/${id}`, details)
}

export function setTaskDone(id: number, done: boolean) {
  return request('PATCH', `tasks/${id}`, { done })
}

export function deleteTask(id: number) {
  return request('DELETE', `tasks/${id}`)
}

export function createRoutine(details: RoutineDetails) {
  return request('POST', 'routines', details)
}

export function updateRoutine(id: number, details: RoutineDetails) {
  return request('PUT', `routines/${id}`, details)
}

export function deleteRoutine(id: number) {
  return request('DELETE', `routines/${id}`)
}

export function createMilestone(details: MilestoneDetails) {
  return request('POST', 'milestones', details)
}

export function updateMilestone(id: number, details: MilestoneDetails) {
  return request('PUT', `milestones/${id}`, details)
}

export function setMilestoneReached(id: number, reached: boolean) {
  return request('PATCH', `milestones/${id}`, { reached })
}

export function deleteMilestone(id: number) {
  return request('DELETE', `milestones/${id}`)
}

// history: the earlier messages. The API does not remember them.
export async function sendMessage(message: string, history: ChatMessage[]): Promise<string> {
  // null: the browser could not reach the server at all
  const response = await send('POST', 'chat', { message, history }).catch(() => null)

  if (response?.status === 502) throw new Error('The AI service did not answer. Try again later.')
  if (response?.status === 503) throw new Error('OPENAI_API_KEY is missing in the .env file.')
  if (!response?.ok) throw new Error('Could not reach the coach. Is the API running?')

  const body: { reply: string } = await response.json()
  return body.reply
}
