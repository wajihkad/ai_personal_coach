import type { Goal } from '../types'

function GoalList({ goals }: { goals: Goal[] }) {
  return (
    <section>
      <h2>Goals</h2>
      <ul>
        {goals.map((goal) => (
          <li key={goal.id}>
            <span className="domain">{goal.domain}</span>
            <span className="description">{goal.description}</span>
          </li>
        ))}
      </ul>
    </section>
  )
}

export default GoalList
