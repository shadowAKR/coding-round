import { Link } from 'react-router-dom'
import type { View } from '../../api/tasks'
import { Button } from '../../components/ui/Button'
import { Notice } from '../../components/ui/Notice'
import { shortDate } from '../../lib/format'
import { useTaskList } from './useTasks'

const empty: Record<View, string> = {
  open: 'No open tasks. New emails appear here on their own.',
  mine: 'You have no open tasks. Take one from Unassigned.',
  unassigned: 'Every open task has a person.',
  new_replies: 'No new replies to finished tasks.',
  done: 'Nothing is done yet.',
  all: 'No emails yet.',
}

export function TaskList({ view, q, selected, search }: { view: View; q: string; selected?: number; search: string }) {
  const tasks = useTaskList(view, q)
  if (tasks.isPending) return <p className="p-5 text-sm text-ink/60">Loading tasks…</p>
  const items = tasks.data?.pages.flatMap((page) => page.items) ?? []

  return (
    <div className="min-h-0 flex-1 overflow-y-auto">
      {tasks.error && <div className="p-3"><Notice>{tasks.error.message}</Notice></div>}
      {!tasks.error && items.length === 0 && (
        <p className="p-5 text-sm text-ink/60">{q ? `Nothing found for “${q}”.` : empty[view]}</p>
      )}
      <ul>
        {items.map((task) => (
          <li key={task.id} className="border-b border-line">
            <Link
              to={{ pathname: `/tasks/${task.id}`, search }}
              aria-current={task.id === selected || undefined}
              className={`block border-l-4 px-4 py-3 ${task.id === selected ? 'border-teal bg-teal-soft' : 'border-transparent hover:bg-mist'}`}
            >
              <span className="flex items-baseline gap-2">
                <span className={`min-w-0 flex-1 truncate font-medium ${task.status === 'done' ? 'text-ink/60' : ''}`}>
                  {task.subject || '(no subject)'}
                </span>
                <time className="text-xs text-ink/60" dateTime={task.last_email_at}>{shortDate(task.last_email_at)}</time>
              </span>
              <span className="mt-0.5 flex items-center gap-2 text-sm text-ink/70">
                <span className="min-w-0 flex-1 truncate">
                  {task.sender}{task.email_count > 1 && ` · ${task.email_count} emails`}
                </span>
                {task.has_new_reply && <span className="rounded bg-flag-soft px-1.5 text-xs font-medium text-flag">New reply</span>}
                {task.status === 'done' && <span className="text-xs">Done</span>}
                <span className={`max-w-28 truncate text-xs ${task.assignee_name ? 'font-medium text-teal' : ''}`}>
                  {task.assignee_name ?? 'Unassigned'}
                </span>
              </span>
            </Link>
          </li>
        ))}
      </ul>
      {tasks.hasNextPage && (
        <div className="p-4 text-center">
          <Button onClick={() => tasks.fetchNextPage()} disabled={tasks.isFetchingNextPage}>Show more</Button>
        </div>
      )}
    </div>
  )
}
