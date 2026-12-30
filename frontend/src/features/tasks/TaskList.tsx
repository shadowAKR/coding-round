import { Link } from 'react-router-dom'
import type { View } from '../../api/tasks'
import { Button } from '../../components/ui/Button'
import { Notice } from '../../components/ui/Notice'
import { Stamp } from '../../components/ui/Stamp'
import { shortDate } from '../../lib/format'
import { useMe } from '../auth/useAuth'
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
  const { data: me } = useMe()
  if (tasks.isPending) return <p className="p-5 text-sm text-muted">Loading tasks…</p>
  const items = tasks.data?.pages.flatMap((page) => page.items) ?? []

  return (
    <div className="min-h-0 flex-1 overflow-y-auto">
      {tasks.error && <div className="p-3"><Notice>{tasks.error.message}</Notice></div>}
      {!tasks.error && items.length === 0 && (
        <p className="p-5 text-sm text-muted">{q ? `Nothing found for “${q}”.` : empty[view]}</p>
      )}
      <ul>
        {items.map((task) => (
          <li key={task.id} className="border-b border-line">
            <Link
              to={{ pathname: `/tasks/${task.id}`, search }}
              aria-current={task.id === selected || undefined}
              className={`flex items-center gap-3 px-3 py-2.5 ${task.id === selected ? 'bg-post-soft' : 'hover:bg-desk'}`}
            >
              <Stamp name={task.assignee_name} mine={task.assignee_id === me?.id} done={task.status === 'done'} />
              <span className="min-w-0 flex-1">
                <span className="flex items-baseline gap-2">
                  <span className={`min-w-0 flex-1 truncate text-[15px] font-semibold ${task.status === 'done' ? 'text-muted' : ''}`}>
                    {task.subject || '(no subject)'}
                  </span>
                  <time className="text-xs text-muted" dateTime={task.last_email_at}>{shortDate(task.last_email_at)}</time>
                </span>
                <span className="mt-0.5 flex items-center gap-2 text-[13px] text-muted">
                  <span className="min-w-0 flex-1 truncate">
                    {task.sender}{task.email_count > 1 && `, ${task.email_count} emails`}
                  </span>
                  {task.due_at && task.status === 'open' && (
                    <span className={`shrink-0 text-xs font-semibold ${new Date(task.due_at) < new Date() ? 'text-alarm' : 'text-ink'}`}>
                      {new Date(task.due_at) < new Date() ? 'Overdue' : 'Due'} {shortDate(task.due_at)}
                    </span>
                  )}
                  {task.has_new_reply && <span className="rounded-[3px] bg-news px-1.5 text-xs font-semibold text-ink">New reply</span>}
                  <span className="max-w-32 truncate text-xs">
                    {task.status === 'done' ? 'Done' : task.assignee_id === null ? 'Unassigned' : task.assignee_id === me?.id ? 'You' : task.assignee_name}
                  </span>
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
