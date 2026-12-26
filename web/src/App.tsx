import { useState } from 'react'
import ActionItem from './components/ActionItem'
import type { Action } from './types'
import './App.css'

const initialActions: Action[] = [
  { id: 1, domain: 'Chess', description: 'Play one slow game', durationMinutes: 30, status: 'pending' },
  { id: 2, domain: 'Guitar', description: 'Play', durationMinutes: 30, status: 'done' },
  { id: 3, domain: 'Piano', description: 'Learn the first 8 bars', durationMinutes: 30, status: 'pending' },
]

function App() {

  const [actions, setActions] = useState(initialActions)

  function toggleAction(id: number) {
    setActions(actions.map((action) =>
      action.id === id
        ? { ...action, status: action.status === 'done' ? 'pending' : 'done' }
        : action
    ))
  }

  const doneCount = actions.filter((action) => action.status === 'done').length

  return (
    <main>
      <h1>Today</h1>
      <ul>
        {actions.map((action) => (
          <ActionItem key={action.id} action={action} onToggle={toggleAction}/>
        ))}
      </ul>
      <p>{doneCount} of {actions.length} done</p>
    </main>
  )
}

export default App
