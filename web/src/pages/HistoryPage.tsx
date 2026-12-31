import { useState } from 'react'
import Calendar from '../calendar/Calendar'
import ErrorMessage from '../shared/ErrorMessage'
import TaskList from '../tasks/TaskList'
import { daysOfMonth, formatLongDay, monthOf } from '../shared/dates'
import { groupByDayDone } from '../tasks/tasks'
import type { Goal, Save } from '../types'
import { useTasks } from '../useList'

type Props = {
  goals: Goal[]
  version: number
  save: Save
}

function HistoryPage({ goals, version, save }: Props) {
  const [month, setMonth] = useState(monthOf(new Date()))
  const [selectedDay, setSelectedDay] = useState<string | null>(null) // null = the whole month

  const days = daysOfMonth(month)
  const firstDay = days[0]
  const lastDay = days[days.length - 1]
  const { tasks, loading, failed } = useTasks(
    `tasks/completed?from=${firstDay}&to=${lastDay}`,
    version,
  )

  const tasksByDay = groupByDayDone(tasks)
  const shownDays = selectedDay ? [selectedDay] : [...tasksByDay.keys()]

  function handleChangeMonth(month: Date) {
    setMonth(month)
    setSelectedDay(null)
  }

  return (
    <>
      <header>
        <h1>History</h1>
        <p>What you have done</p>
      </header>

      <Calendar
        month={month}
        tasksByDay={tasksByDay}
        selectedDay={selectedDay}
        onSelectDay={setSelectedDay}
        onChangeMonth={handleChangeMonth}
      />
      {selectedDay && (
        <button className="add" onClick={() => setSelectedDay(null)}>Show the whole month</button>
      )}

      {failed && <ErrorMessage text="Could not load your history. Is the API running?" />}
      {!loading && tasks.length === 0 && <p>Nothing done this month. Finished tasks appear here.</p>}

      {shownDays.map((day) => (
        <TaskList
          key={day}
          title={formatLongDay(day)}
          tasks={tasksByDay.get(day) ?? []}
          goals={goals}
          save={save}
          hide="day"
        />
      ))}
    </>
  )
}

export default HistoryPage
