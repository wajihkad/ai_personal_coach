import { useState } from 'react'
import { deleteMilestone, setMilestoneReached, updateMilestone } from '../api'
import { formatDay } from '../shared/dates'
import type { Milestone, MilestoneDetails, Save } from '../types'
import MilestoneForm from './MilestoneForm'

type Props = {
  milestone: Milestone
  save: Save
}

// One mini goal of a list: a row, or a form while the user edits it.
function MilestoneItem({ milestone, save }: Props) {
  const [editing, setEditing] = useState(false)
  const reached = milestone.reachedOn !== null

  function handleToggle() {
    save(setMilestoneReached(milestone.id, !reached))
  }

  async function handleSubmit(details: MilestoneDetails) {
    const saved = await save(updateMilestone(milestone.id, details))
    if (saved) setEditing(false)
  }

  function handleDelete() {
    save(deleteMilestone(milestone.id))
  }

  if (editing) {
    return (
      <li>
        <MilestoneForm
          initial={milestone}
          onSubmit={handleSubmit}
          onCancel={() => setEditing(false)}
          onDelete={handleDelete}
        />
      </li>
    )
  }

  return (
    <li className={reached ? 'task done' : 'task'}>
      <label>
        <input type="checkbox" checked={reached} onChange={handleToggle} />
        <span className="description">{milestone.description}</span>
      </label>
      <span className="day">{dayLabel(milestone)}</span>
      <button
        className="edit"
        aria-label={`Edit the mini goal ${milestone.description}`}
        onClick={() => setEditing(true)}
      >
        Edit
      </button>
    </li>
  )
}

// The day it was reached, or the day to reach it by. Nothing if there is no day.
function dayLabel({ reachedOn, dueOn }: Milestone): string {
  if (reachedOn !== null) return `Reached ${shortDay(reachedOn)}`
  if (dueOn !== null) return `By ${shortDay(dueOn)}`
  return ''
}

// 31 Jan 2027: a mini goal can be for next year.
function shortDay(day: string): string {
  return formatDay(day, { day: 'numeric', month: 'short', year: 'numeric' })
}

export default MilestoneItem
