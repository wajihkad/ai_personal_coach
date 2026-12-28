import { useEffect, useState } from 'react'
import { fetchToday, updateStatus } from './api'
import ActionItem from './components/ActionItem'
import ChatBox from './components/ChatBox'
import type { Action } from './types'
import './App.css'

function App() {
  const [actions, setActions] = useState<Action[]>([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')

  // The empty [] means: run once, when the screen first appears.
  useEffect(() => {
    fetchToday()
      .then(setActions)
      .catch(() => setError("Could not load today's actions. Is the API running?"))
      .finally(() => setLoading(false))
  }, [])

  async function reloadToday() {
    try {
      setActions(await fetchToday())
      setError('')
    } catch {
      setError("Could not load today's actions. Is the API running?")
    }
  }

  async function toggleAction(id: number) {
    const action = actions.find((action) => action.id === id)
    if (!action) return

    try {
      const updated = await updateStatus(id, action.status === 'done' ? 'pending' : 'done')
      setActions((current) => current.map((action) => (action.id === id ? updated : action)))
      setError('')
    } catch {
      setError('Your change was not saved. Is the API running?')
    }
  }

  const doneCount = actions.filter((action) => action.status === 'done').length

  return (
    <main>
      <h1>Today</h1>
      <ChatBox onFinished={reloadToday} />
      {error && <p className="error" role="alert">{error}</p>}
      {loading && <p>Loading...</p>}
      {!loading && !error && actions.length === 0 && <p>No actions for today.</p>}
      {actions.length > 0 && (
        <>
          <ul>
            {actions.map((action) => (
              <ActionItem key={action.id} action={action} onToggle={toggleAction} />
            ))}
          </ul>
          <p>{doneCount} of {actions.length} done</p>
        </>
      )}
    </main>
  )
}

export default App
