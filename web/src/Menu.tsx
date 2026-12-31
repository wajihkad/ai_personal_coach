import AddGoal from './goals/AddGoal'
import { goalColor } from './shared/goalColor'
import type { Goal, Page, Save } from './types'

type Props = {
  page: Page
  goals: Goal[]
  goalsFailed: boolean
  todayLeft: number
  onSelect: (page: Page) => void
  save: Save
}

function Menu({ page, goals, goalsFailed, todayLeft, onSelect, save }: Props) {
  return (
    <nav className="menu">
      <p className="brand">
        <img src="/favicon.svg" alt="" />
        Sherpa
      </p>
      <button
        aria-current={page.name === 'today' ? 'page' : undefined}
        onClick={() => onSelect({ name: 'today' })}
      >
        Today {todayLeft > 0 && <span className="count">{todayLeft}</span>}
      </button>
      <button
        aria-current={page.name === 'history' ? 'page' : undefined}
        onClick={() => onSelect({ name: 'history' })}
      >
        History
      </button>
      <h2>Goals</h2>
      {goalsFailed && <p className="error">Not loaded</p>}
      {goals.map((goal) => (
        <button
          key={goal.id}
          aria-current={page.name === 'goal' && page.goalId === goal.id ? 'page' : undefined}
          onClick={() => onSelect({ name: 'goal', goalId: goal.id })}
        >
          <span className="dot" style={{ background: goalColor(goal.id) }} />
          {goal.domain}
          {goal.tasksLeft > 0 && <span className="count">{goal.tasksLeft}</span>}
        </button>
      ))}
      <AddGoal save={save} />
    </nav>
  )
}

export default Menu
