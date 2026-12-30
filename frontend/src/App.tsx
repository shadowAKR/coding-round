import { useQueryClient } from '@tanstack/react-query'
import { useEffect } from 'react'
import { Navigate, Route, Routes } from 'react-router-dom'
import { Notice } from './components/ui/Notice'
import { useMe } from './features/auth/useAuth'
import { AuthPage } from './pages/AuthPage'
import { InboxPage } from './pages/InboxPage'
import { MyTimePage } from './pages/MyTimePage'

export function App() {
  const { data: me, error, isPending } = useMe()
  const client = useQueryClient()
  useEffect(() => {
    // Signed out or expired: the next person on this computer must not see cached emails.
    // As an effect it runs after the inbox is gone, so nothing fetches them again.
    if (me === null) client.removeQueries({ predicate: (query) => query.queryKey[0] !== 'me' })
  }, [me, client])
  if (isPending) return <p className="p-10 text-muted">Loading…</p>
  if (me === undefined) return <div className="p-10"><Notice>{error?.message}</Notice></div>
  if (me === null) {
    return (
      <Routes>
        <Route path="/signup" element={<AuthPage key="signup" mode="signup" />} />
        <Route path="*" element={<AuthPage key="login" mode="login" />} />
      </Routes>
    )
  }
  return (
    <Routes>
      <Route path="/" element={<InboxPage me={me} />} />
      <Route path="/tasks/:id" element={<InboxPage me={me} />} />
      <Route path="/time" element={<MyTimePage me={me} />} />
      <Route path="*" element={<Navigate to="/" replace />} />
    </Routes>
  )
}
