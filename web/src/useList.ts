import { useEffect, useState } from 'react'
import { fetchList } from './api'
import type { Goal, Milestone, Routine, Task } from './types'

export function useTasks(path: string, version: number) {
  const { items, loading, failed } = useList<Task>(path, version)
  return { tasks: items, loading, failed }
}

export function useGoals(version: number) {
  const { items, failed } = useList<Goal>('goals', version)
  return { goals: items, failed }
}

export function useRoutines(goalId: number, version: number) {
  const { items, loading, failed } = useList<Routine>(`goals/${goalId}/routines`, version)
  return { routines: items, loading, failed }
}

export function useMilestones(goalId: number, version: number) {
  const { items, loading, failed } = useList<Milestone>(`goals/${goalId}/milestones`, version)
  return { milestones: items, loading, failed }
}

// Loads a list, and loads it again when `path` or `version` changes.
// <Item> is the type of what is in the list: Goal, Task, Routine or Milestone.
function useList<Item>(path: string, version: number) {
  const [items, setItems] = useState<Item[]>([])
  const [loading, setLoading] = useState(true) // false after the first good answer
  const [failed, setFailed] = useState(false)

  useEffect(() => {
    let outdated = false

    async function load() {
      try {
        const items = await fetchList<Item>(path)
        if (outdated) return
        setItems(items)
        setLoading(false)
        setFailed(false)
      } catch {
        if (!outdated) setFailed(true)
      }
    }

    load()

    // React calls this function before the next load. Without it, a slow old answer
    // could replace a newer one.
    return () => {
      outdated = true
    }
  }, [path, version])

  return { items, loading, failed }
}
