import type { Milestone, Save } from '../types'
import MilestoneItem from './MilestoneItem'

type Props = {
  milestones: Milestone[]
  save: Save
}

// The mini goals of a goal, and how many are reached. Finishing tasks does not count.
function MilestoneList({ milestones, save }: Props) {
  if (milestones.length === 0) return null

  const reached = milestones.filter((milestone) => milestone.reachedOn !== null).length

  return (
    <section>
      <h2>Mini goals</h2>
      <label className="progress">
        {reached} of {milestones.length} reached
        <progress value={reached} max={milestones.length} />
      </label>
      <ul>
        {milestones.map((milestone) => (
          <MilestoneItem key={milestone.id} milestone={milestone} save={save} />
        ))}
      </ul>
    </section>
  )
}

export default MilestoneList
