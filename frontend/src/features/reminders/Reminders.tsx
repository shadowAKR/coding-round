import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { Link } from 'react-router-dom'
import { getReminders, markReminderSeen } from '../../api/reminders'
import { fullDate } from '../../lib/format'

/** Your tasks that are due soon. Live updates refetch them. */
export function Reminders() {
  const client = useQueryClient()
  const { data: reminders = [] } = useQuery({ queryKey: ['reminders'], queryFn: getReminders })
  const seen = useMutation({
    mutationFn: markReminderSeen,
    onSettled: () => client.invalidateQueries({ queryKey: ['reminders'] }),
  })
  if (reminders.length === 0) return null

  return (
    <ul aria-label="Reminders" className="max-h-32 overflow-y-auto bg-news text-sm font-semibold">
      {reminders.map((reminder) => (
        <li key={reminder.id} className="flex items-center gap-3 px-4 py-1.5">
          <span className="min-w-0 flex-1">
            <Link to={`/tasks/${reminder.task_id}`} className="break-words underline">{reminder.subject || '(no subject)'}</Link>
            {new Date(reminder.due_at) < new Date() ? ' was due ' : ' is due '}{fullDate(reminder.due_at)}
          </span>
          <button
            type="button" disabled={seen.isPending} onClick={() => seen.mutate(reminder.id)}
            aria-label={`Dismiss the reminder for ${reminder.subject}`} className="rounded px-2 py-1 underline"
          >
            Dismiss
          </button>
        </li>
      ))}
    </ul>
  )
}
