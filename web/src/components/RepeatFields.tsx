import { useState } from 'react'
import { DEFAULT_RULE, readRrule, toRrule, WEEKDAYS } from '../rrule'
import type { Frequency, SimpleRule } from '../rrule'

type Props = {
  rrule: string
  onChange: (rrule: string) => void
}

// The part of the routine form that chooses when it happens.
function RepeatFields({ rrule, onChange }: Props) {
  const simpleRule = readRrule(rrule)
  const [custom, setCustom] = useState(simpleRule === null)
  const rule = simpleRule ?? DEFAULT_RULE

  function change(changes: Partial<SimpleRule>) {
    onChange(toRrule({ ...rule, ...changes }))
  }

  function handleRepeat(choice: string) {
    setCustom(choice === 'CUSTOM')
    if (choice !== 'CUSTOM') change({ frequency: choice as Frequency })
  }

  function handleWeekday(code: string, checked: boolean) {
    const codes = WEEKDAYS.map((day) => day.code)
    // Going through all the days keeps them in order: Monday first.
    change({
      weekdays: codes.filter((c) => (c === code ? checked : rule.weekdays.includes(c))),
    })
  }

  return (
    <>
      <label>
        Repeat
        <select
          value={custom ? 'CUSTOM' : rule.frequency}
          onChange={(event) => handleRepeat(event.target.value)}
        >
          <option value="DAILY">By day</option>
          <option value="WEEKLY">By week</option>
          <option value="MONTHLY">By month</option>
          <option value="CUSTOM">Custom rule</option>
        </select>
      </label>

      {custom && (
        <label className="rule">
          Rule (RRULE)
          <input required value={rrule} onChange={(event) => onChange(event.target.value)} />
        </label>
      )}

      {!custom && (
        <label>
          {INTERVAL_LABELS[rule.frequency]}
          <input
            type="number"
            required
            min={1}
            value={rule.interval || ''}
            onChange={(event) => change({ interval: Number(event.target.value) })}
          />
        </label>
      )}

      {!custom && rule.frequency === 'MONTHLY' && (
        <label>
          Day of the month
          <input
            type="number"
            required
            min={1}
            max={31}
            value={rule.monthDay || ''}
            onChange={(event) => change({ monthDay: Number(event.target.value) })}
          />
        </label>
      )}

      {!custom && rule.frequency === 'MONTHLY' && rule.monthDay > 28 && (
        <p className="hint wide">Months without this day are skipped.</p>
      )}

      {!custom && rule.frequency === 'WEEKLY' && (
        <fieldset className="weekdays wide">
          <legend>On</legend>
          {WEEKDAYS.map((day) => (
            <label key={day.code}>
              <input
                type="checkbox"
                required={rule.weekdays.length === 0} // at least one day
                checked={rule.weekdays.includes(day.code)}
                onChange={(event) => handleWeekday(day.code, event.target.checked)}
              />
              {day.name}
            </label>
          ))}
        </fieldset>
      )}
    </>
  )
}

const INTERVAL_LABELS = {
  DAILY: 'Every how many days',
  WEEKLY: 'Every how many weeks',
  MONTHLY: 'Every how many months',
}

export default RepeatFields
