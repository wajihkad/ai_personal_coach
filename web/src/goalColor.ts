// Each goal always has the same colour. The six colours are in index.css.
export function goalColor(goalId: number): string {
  return `var(--goal-${goalId % 6})`
}
