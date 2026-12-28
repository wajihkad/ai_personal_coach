import { useEffect, useState } from 'react'
import { fetchTasks } from './api'
import type { Task } from './types'

// Loads a list of tasks, and loads it again when `path` or `version` changes.
export function useTasks(path: string, version: number) {
  const [tasks, setTasks] = useState<Task[]>([])
  const [loading, setLoading] = useState(true) // false after the first good answer
  const [failed, setFailed] = useState(false)

  useEffect(() => {
    let outdated = false

    async function load() {
      try {
        const tasks = await fetchTasks(path)
        if (outdated) return
        setTasks(tasks)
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

  return { tasks, loading, failed }
}
