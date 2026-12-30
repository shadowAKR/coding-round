import type { TaskEvent } from '../../api/tasks'
import { dayName, duration, fullDate } from '../../lib/format'

function describe({ kind, actor_name, details }: TaskEvent): string {
  const who = actor_name ?? 'Someone'
  switch (kind) {
    case 'email': return actor_name ? `${who} wrote a reply` : `Email from ${details.sender}`
    case 'taken': return `${who} took the task`
    case 'assigned': return details.to ? `${who} gave the task to ${details.to}` : `${who} removed ${details.from} from the task`
    case 'done': return `${who} marked the task as done`
    case 'reopened': return `${who} reopened the task`
    case 'seen': return `${who} saw the new reply`
    case 'merged': return `Task ${details.other_task_id} turned out to be the same conversation and was joined`
    case 'due': return details.at ? `${who} set the due date to ${fullDate(String(details.at))}` : `${who} removed the due date`
    case 'time_logged': return `${who} added ${duration(Number(details.minutes))} for ${dayName(String(details.day))}`
    case 'time_changed': return `${who} changed a time entry to ${duration(Number(details.minutes))} for ${dayName(String(details.day))}`
    case 'time_removed': return `${who} deleted ${duration(Number(details.minutes))} for ${dayName(String(details.day))}`
    default: return `${who}: ${kind}`
  }
}

export function History({ events }: { events: TaskEvent[] }) {
  return (
    <details className="rounded border border-line bg-white p-4 text-sm">
      <summary className="cursor-pointer text-base font-bold">History</summary>
      <ul className="mt-3 space-y-1.5">
        {events.map((event) => (
          <li key={event.id} className="flex justify-between gap-4">
            <span>{describe(event)}</span>
            <time className="shrink-0 text-muted" dateTime={event.created_at}>{fullDate(event.created_at)}</time>
          </li>
        ))}
      </ul>
    </details>
  )
}
