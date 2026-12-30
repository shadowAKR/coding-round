import { NavLink } from 'react-router-dom'
import type { User } from '../../api/auth'
import { Reminders } from '../../features/reminders/Reminders'
import { useLogout } from '../../features/auth/useAuth'

const tab = ({ isActive }: { isActive: boolean }) =>
  `rounded px-3 py-1.5 text-sm font-semibold ${isActive ? 'bg-white text-ink' : 'text-white hover:bg-white/15'}`

export function AppHeader({ me, connected, onTasks }: { me: User; connected: boolean; onTasks: boolean }) {
  const logout = useLogout()
  return (
    <>
      <header className="bar flex items-center gap-1 bg-ink px-3 py-2 text-white md:px-4">
        <span className="mr-3 hidden text-lg font-bold tracking-tight sm:inline">Team Inbox</span>
        <nav aria-label="Main" className="flex gap-1">
          <NavLink to="/" className={() => tab({ isActive: onTasks })}>Tasks</NavLink>
          <NavLink to="/time" className={tab}>My time</NavLink>
        </nav>
        <span className="min-w-0 flex-1 truncate px-2 text-right text-sm">
          {me.name}<span className="hidden md:inline">, {me.team}</span>
        </span>
        <button
          type="button" onClick={() => logout.mutate()} disabled={logout.isPending}
          className="shrink-0 rounded border border-edge px-3 py-1.5 text-sm font-semibold hover:bg-white/15"
        >
          Sign out
        </button>
      </header>
      <Reminders />
      <div role="status">
        {!connected && (
          <p className="bg-news px-4 py-2 text-sm font-semibold">Connection lost, so this page may be out of date. Reconnecting…</p>
        )}
      </div>
    </>
  )
}
