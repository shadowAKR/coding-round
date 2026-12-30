import { Link } from 'react-router-dom'
import type { User } from '../api/auth'
import { AppHeader } from '../components/ui/AppHeader'
import { Notice } from '../components/ui/Notice'
import { useLiveUpdates } from '../features/live/useLiveUpdates'
import { useMyTime } from '../features/time-logs/useTimeLogs'
import { dayName, duration } from '../lib/format'

export function MyTimePage({ me }: { me: User }) {
  const connected = useLiveUpdates()
  const { data, error, isPending } = useMyTime()

  return (
    <div className="min-h-dvh">
      <AppHeader me={me} connected={connected} onTasks={false} />
      <main className="mx-auto max-w-4xl px-4 py-6 md:py-8">
        <h1 className="text-3xl font-bold tracking-tight">My time</h1>
        <p className="mt-1 mb-6 text-sm text-muted">Your entries from the last 60 days</p>
        {error && <Notice>{error.message}</Notice>}
        {isPending && <p className="text-sm text-muted">Loading your time…</p>}
        {data?.days?.length === 0 && <p>No time added yet. Open a task you have and add the minutes you worked on it.</p>}
        {data?.days?.map((day) => (
          <section key={day.work_date} className="flex flex-wrap gap-x-8 gap-y-2 border-t-2 border-ink py-4">
            <div className="flex w-full items-baseline justify-between sm:block sm:w-40">
              <h2 className="font-semibold">{dayName(day.work_date)}</h2>
              <strong className="text-2xl font-bold tracking-tight">{duration(day.total_minutes)}</strong>
            </div>
            <ul className="min-w-0 flex-1 basis-80">
              {day.items.map((entry) => (
                <li key={entry.id} className="flex gap-4 border-b border-line py-2 text-sm last:border-0">
                  <strong className="w-20 shrink-0 font-semibold">{duration(entry.minutes)}</strong>
                  <span className="min-w-0 flex-1">
                    <Link to={`/tasks/${entry.task_id}`} className="font-semibold break-words text-post underline hover:text-ink">
                      {entry.subject || '(no subject)'}
                    </Link>
                    {entry.note && <span className="block break-words">{entry.note}</span>}
                  </span>
                </li>
              ))}
            </ul>
          </section>
        ))}
      </main>
    </div>
  )
}
