import { useEffect, useState } from 'react'
import { fetchGoals, fetchToday, setTaskDone } from './api'
import ChatBox from './components/ChatBox'
import GoalList from './components/GoalList'
import TaskList from './components/TaskList'
import type { Goal, Task } from './types'
import './App.css'

function App() {
  const [today, setToday] = useState<Task[]>([])
  const [goals, setGoals] = useState<Goal[]>([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')

  // The empty [] means: run once, when the screen first appears.
  useEffect(() => {
    // Promise.all sends the requests together and waits for all of them.
    Promise.all([fetchToday(), fetchGoals()])
      .then(([today, goals]) => {
        setToday(today)
        setGoals(goals)
      })
      .catch(() => setError('Could not load your data. Is the API running?'))
      .finally(() => setLoading(false))
  }, [])

  async function reloadToday() {
    try {
      setToday(await fetchToday())
      setError('')
    } catch {
      setError("Could not load today's tasks. Is the API running?")
    }
  }

  async function toggleTask(task: Task) {
    try {
      const updated = await setTaskDone(task.id, task.completedAt === null)
      setToday((current) => current.map((task) => (task.id === updated.id ? updated : task)))
      setError('')
    } catch {
      setError('Your change was not saved. Is the API running?')
    }
  }

  return (
    <main>
      <h1>Personal Coach</h1>
      <ChatBox onFinished={reloadToday} />
      {error && <p className="error" role="alert">{error}</p>}
      {loading ? (
        <p>Loading...</p>
      ) : (
        <>
          <TaskList title="Today" tasks={today} onToggle={toggleTask} />
          <GoalList goals={goals} />
        </>
      )}
    </main>
  )
}

export default App
