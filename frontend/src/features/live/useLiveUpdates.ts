import { useQueryClient } from '@tanstack/react-query'
import { useEffect, useState } from 'react'

/** Refetches what changed. After every reconnect everything is refetched, so nothing is missed. */
export function useLiveUpdates(): boolean {
  const client = useQueryClient()
  const [connected, setConnected] = useState(true)

  useEffect(() => {
    let socket: WebSocket
    let retry: ReturnType<typeof setTimeout>
    let refresh: ReturnType<typeof setTimeout> | undefined
    let attempts = 0
    let stopped = false

    // Many emails can arrive together: refetch at most about five times a second
    const refetch = () => {
      refresh ??= setTimeout(() => {
        refresh = undefined
        client.invalidateQueries({ predicate: (query) => query.queryKey[0] !== 'me' && query.queryKey[0] !== 'users' })
      }, 200)
    }

    function connect() {
      const scheme = location.protocol === 'https:' ? 'wss' : 'ws'
      socket = new WebSocket(`${scheme}://${location.host}/api/ws`)
      socket.onopen = () => {
        attempts = 0
        setConnected(true)
        refetch()
      }
      socket.onmessage = refetch
      socket.onclose = () => {
        if (stopped) return
        setConnected(false)
        client.invalidateQueries({ queryKey: ['me'] }) // signed out? then the sign-in screen appears
        retry = setTimeout(connect, Math.min(500 * 2 ** attempts++, 5000))
      }
    }
    connect()
    return () => {
      stopped = true
      clearTimeout(retry)
      clearTimeout(refresh)
      socket.close()
    }
  }, [client])

  return connected
}
