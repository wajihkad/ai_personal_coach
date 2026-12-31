import type { CommonDetails, Goal } from '../types'

type Props = {
  label: string // Task or Routine
  placeholder: string
  details: CommonDetails
  goals: Goal[]
  onChange: (changes: Partial<CommonDetails>) => void
}

// The fields that TaskForm and RoutineForm share.
function CommonFields({ label, placeholder, details, goals, onChange }: Props) {
  return (
    <>
      <label className="wide">
        {label}
        <input
          autoFocus
          required
          pattern=".*\S.*"
          title="Write what you want to do"
          placeholder={placeholder}
          value={details.description}
          onChange={(event) => onChange({ description: event.target.value })}
        />
      </label>
      <label>
        Goal
        <select
          value={details.goalId}
          onChange={(event) => onChange({ goalId: Number(event.target.value) })}
        >
          {goals.map((goal) => (
            <option key={goal.id} value={goal.id}>{goal.domain}</option>
          ))}
        </select>
      </label>
      <label>
        Minutes
        <input
          type="number"
          required
          min={5}
          value={details.durationMinutes || ''}
          onChange={(event) => onChange({ durationMinutes: Number(event.target.value) })}
        />
      </label>
    </>
  )
}

export default CommonFields
