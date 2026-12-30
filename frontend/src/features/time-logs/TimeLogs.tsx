import { useState } from 'react'
import { Button } from '../../components/ui/Button'
import { Notice } from '../../components/ui/Notice'
import { dayName, duration } from '../../lib/format'
import { useMe } from '../auth/useAuth'
import { TimeLogForm } from './TimeLogForm'
import { useDeleteTimeLog, useTaskTime } from './useTimeLogs'

export function TimeLogs({ taskId, assigneeId }: { taskId: number; assigneeId: number | null }) {
  const { data: me } = useMe()
  const { data, error } = useTaskTime(taskId)
  const remove = useDeleteTimeLog()
  const [editing, setEditing] = useState<number | null>(null)
  const entries = data?.items ?? []
  const holdsTask = me != null && me.id === assigneeId

  return (
    <section aria-labelledby="time-heading" className="rounded border border-line bg-white px-4 pt-3.5 pb-1">
      <div className="flex justify-between pb-3 text-lg font-bold">
        <h2 id="time-heading">Time spent</h2>
        <span>{duration(data?.total_minutes ?? 0)}</span>
      </div>
      {error && <div className="pb-3"><Notice>{error.message}</Notice></div>}
      {remove.error && <div className="pb-3"><Notice onClose={() => remove.reset()}>{remove.error.message}</Notice></div>}
      <ul>
        {entries.map((entry) => (
          <li key={entry.id}>
            {editing === entry.id ? (
              <TimeLogForm taskId={taskId} entry={entry} onDone={() => setEditing(null)} />
            ) : (
              <div className="flex flex-wrap items-center gap-x-4 border-t border-line py-2 text-sm">
                <strong className="w-20 font-semibold">{duration(entry.minutes)}</strong>
                <span className="min-w-40 flex-1 break-words">{entry.note}</span>
                <span className="text-muted">{entry.user_name}, {dayName(entry.work_date)}</span>
                {entry.user_id === me?.id && (
                  <span className="-mr-2 flex">
                    <Button look="link" className="px-2!" onClick={() => setEditing(entry.id)}>Edit</Button>
                    <Button look="link" className="px-2!" disabled={remove.isPending} onClick={() => remove.mutate(entry.id)}>Delete</Button>
                  </span>
                )}
              </div>
            )}
          </li>
        ))}
      </ul>
      {holdsTask
        ? <TimeLogForm taskId={taskId} />
        : <p className="border-t border-line py-3 text-sm text-muted">Only the person who has this task can add time.</p>}
    </section>
  )
}
