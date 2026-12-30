import { useState } from 'react'
import { Link } from 'react-router-dom'
import type { TaskChange } from '../../api/tasks'
import { Button } from '../../components/ui/Button'
import { Notice } from '../../components/ui/Notice'
import { Stamp } from '../../components/ui/Stamp'
import { useMe, useUsers } from '../auth/useAuth'
import { EmailCard } from '../emails/EmailCard'
import { TimeLogs } from '../time-logs/TimeLogs'
import { ReplyForm } from '../emails/ReplyForm'
import { DueDate } from './DueDate'
import { History } from './History'
import { useTask, useTaskAction } from './useTasks'

export function TaskView({ id, search }: { id: number; search: string }) {
  const [emailLimit, setEmailLimit] = useState(50)
  const { data: task, error, isPending } = useTask(id, emailLimit)
  const { data: users = [] } = useUsers()
  const { data: me } = useMe()
  const action = useTaskAction(id)

  if (isPending) return <p className="p-6 text-sm text-muted">Loading conversation…</p>
  if (!task) return <div className="p-6"><Notice>{error?.message}</Notice></div>

  const change = (what: TaskChange) => action.mutate({ kind: 'change', version: task.version, change: what })
  const busy = action.isPending
  const mine = task.assignee_id !== null && task.assignee_id === me?.id
  const state = task.status === 'done'
    ? 'Done'
    : mine ? 'You have this task' : task.assignee_name ? `${task.assignee_name} has this task` : 'Nobody has this task yet'

  return (
    <div className="mx-auto max-w-3xl space-y-4 p-4 md:p-6">
      <Link to={{ pathname: '/', search }} className="text-sm font-medium text-post underline md:hidden">Back to tasks</Link>
      <header className="space-y-3">
        <h1 className="text-2xl font-bold md:text-[28px] tracking-tight break-words">{task.subject || '(no subject)'}</h1>
        <div className="flex flex-wrap items-center gap-2.5">
          <Stamp name={task.assignee_name} mine={mine} done={task.status === 'done'} />
          <span className="mr-2 font-semibold">{state}</span>
          {task.status === 'open' && !task.assignee_id && (
            <Button look="primary" disabled={busy} onClick={() => action.mutate({ kind: 'take' })}>Take</Button>
          )}
          <label className="flex items-center gap-2 text-sm">
            <span className="text-muted">Person</span>
            <select
              value={task.assignee_id ?? ''} disabled={busy}
              onChange={(event) => change({ assignee_id: event.target.value ? Number(event.target.value) : null })}
              className="max-w-48 rounded border border-edge bg-white px-2 py-2 font-semibold"
            >
              <option value="">Unassigned</option>
              {task.assignee_id && !users.some((user) => user.id === task.assignee_id) && (
                <option value={task.assignee_id}>{task.assignee_name}</option>
              )}
              {users.map((user) => <option key={user.id} value={user.id}>{user.name}</option>)}
            </select>
          </label>
          {task.status === 'open'
            ? <Button look={mine ? 'primary' : 'quiet'} disabled={busy} onClick={() => change({ status: 'done' })}>Mark as done</Button>
            : <Button disabled={busy} onClick={() => change({ status: 'open' })}>Reopen</Button>}
        </div>
        <DueDate dueAt={task.due_at} busy={busy} onChange={(due_at) => change({ due_at })} />
        {task.has_new_reply && (
          <div className="flex items-center gap-3 rounded bg-news px-3.5 py-2 text-sm font-semibold">
            <span className="flex-1">A new reply arrived after this task was done.</span>
            <Button disabled={busy} onClick={() => change({ has_new_reply: false })}>Seen</Button>
          </div>
        )}
        {action.error && <Notice onClose={() => action.reset()}>{action.error.message}</Notice>}
        {error && <Notice>{error.message}</Notice>}
      </header>
      {task.email_count > task.emails.length && emailLimit < 1000 && (
        <Button onClick={() => setEmailLimit(1000)}>Show older emails ({task.email_count - task.emails.length})</Button>
      )}
      {task.emails.map((email) => <EmailCard key={email.id} email={email} />)}
      <ReplyForm taskId={task.id} />
      <TimeLogs taskId={task.id} assigneeId={task.assignee_id} />
      <History events={task.events} />
    </div>
  )
}
