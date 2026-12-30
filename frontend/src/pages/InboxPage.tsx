import { useState } from 'react'
import { useParams, useSearchParams } from 'react-router-dom'
import type { User } from '../api/auth'
import type { View } from '../api/tasks'
import { Button } from '../components/ui/Button'
import { useLogout } from '../features/auth/useAuth'
import { useLiveUpdates } from '../features/live/useLiveUpdates'
import { TaskList } from '../features/tasks/TaskList'
import { TaskView } from '../features/tasks/TaskView'
import { useDebounced } from '../hooks/useDebounced'

const views: [View, string][] = [
  ['open', 'Open'], ['mine', 'Mine'], ['unassigned', 'Unassigned'], ['new_replies', 'New replies'], ['done', 'Done'], ['all', 'All'],
]

export function InboxPage({ me }: { me: User }) {
  const { id } = useParams()
  const [params, setParams] = useSearchParams()
  const [typed, setTyped] = useState('')
  const q = useDebounced(typed.trim())
  const connected = useLiveUpdates()
  const logout = useLogout()
  const view = views.find(([key]) => key === params.get('view'))?.[0] ?? 'open'
  const taskId = id && /^\d+$/.test(id) ? Number(id) : undefined
  const search = `?${params}`

  return (
    <div className="flex h-dvh flex-col">
      <header className="flex items-center gap-4 bg-ink px-4 py-2.5 text-white">
        <span className="font-semibold">Team Inbox</span>
        <span role="status" className="flex-1 text-sm text-white/80">{connected ? '' : 'Connection lost. Reconnecting…'}</span>
        <span className="hidden text-sm sm:inline">{me.name} · {me.team}</span>
        <Button className="text-ink" onClick={() => logout.mutate()}>Sign out</Button>
      </header>
      <div className="flex min-h-0 flex-1">
        <section aria-label="Tasks" className={`w-full flex-col border-r border-line bg-white md:flex md:w-[26rem] ${taskId ? 'hidden' : 'flex'}`}>
          <div className="space-y-3 border-b border-line p-3">
            <input
              type="search" aria-label="Search all emails" placeholder="Search all emails" value={typed} maxLength={200}
              onChange={(event) => setTyped(event.target.value)}
              className="w-full rounded-md border border-line px-3 py-2 text-sm"
            />
            <nav aria-label="Show tasks" className="flex flex-wrap gap-1">
              {views.map(([key, label]) => (
                <button
                  key={key} type="button" aria-pressed={!q && view === key}
                  onClick={() => { setTyped(''); setParams({ view: key }) }}
                  className={`rounded-md px-2 py-1 text-sm ${!q && view === key ? 'bg-ink text-white' : 'hover:bg-mist'}`}
                >
                  {label}
                </button>
              ))}
            </nav>
          </div>
          <TaskList view={q ? 'all' : view} q={q} selected={taskId} search={search} />
        </section>
        <main className={`min-w-0 flex-1 overflow-y-auto ${taskId ? '' : 'hidden md:block'}`}>
          {taskId
            ? <TaskView key={taskId} id={taskId} search={search} />
            : <p className="p-10 text-ink/60">Choose a task to read its emails.</p>}
        </main>
      </div>
    </div>
  )
}
