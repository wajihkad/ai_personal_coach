import { useEffect, useState } from 'react'
import { fetchGoals, RefusedError } from './api'
import ChatBox from './components/ChatBox'
import ErrorMessage from './components/ErrorMessage'
import Menu from './components/Menu'
import GoalPage from './pages/GoalPage'
import HistoryPage from './pages/HistoryPage'
import TodayPage from './pages/TodayPage'
import { isDone } from './tasks'
import type { Goal, Page } from './types'
import { useTasks } from './useList'
import './App.css'

function App() {
  const [page, setPage] = useState<Page>({ name: 'today' })
  const [goals, setGoals] = useState<Goal[]>([])
  const [goalsFailed, setGoalsFailed] = useState(false)
  const [saveError, setSaveError] = useState('')
  // Adding 1 to the version makes every list on the screen load again.
  const [version, setVersion] = useState(0)
  const today = useTasks('tasks/today', version)

  useEffect(() => {
    fetchGoals()
      .then((goals) => {
        setGoals(goals)
        setGoalsFailed(false)
      })
      .catch(() => setGoalsFailed(true))
  }, [version])

  function reload() {
    setVersion((version) => version + 1)
  }

  // Waits for a change to be saved, then reloads the screen. Gives false if it failed.
  async function save(request: Promise<unknown>): Promise<boolean> {
    try {
      await request
      setSaveError('')
      return true
    } catch (error) {
      const refused = error instanceof RefusedError
      const advice = refused ? 'Check what you wrote.' : 'Is the API running?'
      setSaveError(`Your change was not saved. ${advice}`)
      return false
    } finally {
      reload()
    }
  }

  const todayLeft = today.tasks.filter((task) => !isDone(task)).length
  const goal = page.name === 'goal' ? goals.find((goal) => goal.id === page.goalId) : undefined

  return (
    <div className="app">
      <Menu
        page={page}
        goals={goals}
        goalsFailed={goalsFailed}
        todayLeft={todayLeft}
        onSelect={setPage}
      />

      <main>
        {saveError && <ErrorMessage text={saveError} />}

        {page.name === 'today' && (
          <TodayPage
            tasks={today.tasks}
            loading={today.loading}
            failed={today.failed}
            goals={goals}
            save={save}
          />
        )}
        {page.name === 'history' && <HistoryPage goals={goals} version={version} save={save} />}
        {/* The key gives each goal its own page: nothing stays from the previous one. */}
        {goal && <GoalPage key={goal.id} goal={goal} goals={goals} version={version} save={save} />}
      </main>

      <ChatBox onFinished={reload} />
    </div>
  )
}

export default App
