import type { Action } from '../types'

function ActionItem({ action, onToggle }: { action: Action; onToggle: (id: number) => void }) {
  return (
    <li className={action.status === 'done' ? 'done' : ''}>
        <input
        type="checkbox"
        checked={action.status === 'done'}
        onChange={() => onToggle(action.id)}
        />
        <span className="domain">{action.domain}</span>
        <span className="description">{action.description}</span>
        <span>{action.durationMinutes} min</span>
    </li>
  )
}

export default ActionItem