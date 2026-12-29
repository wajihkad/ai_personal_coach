import type { Goal, Routine, Save } from '../types'
import RoutineItem from './RoutineItem'

type Props = {
  routines: Routine[]
  goals: Goal[]
  save: Save
}

function RoutineList({ routines, goals, save }: Props) {
  if (routines.length === 0) return null

  return (
    <section>
      <h2>Routines</h2>
      <ul>
        {routines.map((routine) => (
          <RoutineItem key={routine.id} routine={routine} goals={goals} save={save} />
        ))}
      </ul>
    </section>
  )
}

export default RoutineList
