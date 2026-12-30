import { useState } from 'react'
import { Link } from 'react-router-dom'
import type { TaskChange } from '../../api/tasks'
import { Button } from '../../components/ui/Button'
import { Notice } from '../../components/ui/Notice'
import { useUsers } from '../auth/useAuth'
import { EmailCard } from '../emails/EmailCard'
import { History } from './History'
import { useTask, useTaskAction } from './useTasks'

export function TaskView({ id, search }: { id: number; search: string }) {
  const [emailLimit, setEmailLimit] = useState(50)
  const { data: task, error, isPending } = useTask(id, emailLimit)
  const { data: users = [] } = useUsers()
  const action = useTaskAction(id)

  if (isPending) return <p className="p-6 text-sm text-ink/60">Loading conversation…</p>
  if (!task) return <div className="p-6"><Notice>{error?.message}</Notice></div>

  const change = (what: TaskChange) => action.mutate({ kind: 'change', version: task.version, change: what })
  const busy = action.isPending

  return (
    <div className="mx-auto max-w-3xl space-y-4 p-4 md:p-6">
      <Link to={{ pathname: '/', search }} className="text-sm font-medium text-teal underline md:hidden">Back to tasks</Link>
      <header className="space-y-3">
        <h1 className="text-2xl font-semibold tracking-tight break-words">{task.subject || '(no subject)'}</h1>
        <div className="flex flex-wrap items-center gap-2">
          {task.status === 'open' && !task.assignee_id && (
            <Button look="primary" disabled={busy} onClick={() => action.mutate({ kind: 'take' })}>Take</Button>
          )}
          <label className="flex items-center gap-2 text-sm">
            Person
            <select
              value={task.assignee_id ?? ''} disabled={busy}
              onChange={(event) => change({ assignee_id: event.target.value ? Number(event.target.value) : null })}
              className="rounded-md border border-line bg-white px-2 py-1.5"
            >
              <option value="">Unassigned</option>
              {task.assignee_id && !users.some((user) => user.id === task.assignee_id) && (
                <option value={task.assignee_id}>{task.assignee_name}</option>
              )}
              {users.map((user) => <option key={user.id} value={user.id}>{user.name}</option>)}
            </select>
          </label>
          {task.status === 'open'
            ? <Button disabled={busy} onClick={() => change({ status: 'done' })}>Mark as done</Button>
            : <Button disabled={busy} onClick={() => change({ status: 'open' })}>Reopen</Button>}
          {task.status === 'done' && <span className="text-sm text-ink/70">This task is done</span>}
        </div>
        {task.has_new_reply && (
          <div className="flex items-center gap-3 rounded-md bg-flag-soft px-3 py-2 text-sm text-flag">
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
      <History events={task.events} />
    </div>
  )
}
