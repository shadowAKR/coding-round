import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { fireEvent, render, screen } from '@testing-library/react'
import { MemoryRouter } from 'react-router-dom'
import { expect, test, vi } from 'vitest'
import { App } from './App'

test('sign out shows the sign-in screen and forgets the emails', async () => {
  vi.stubGlobal('WebSocket', class { close() {} })
  vi.stubGlobal('fetch', async (url: string) => {
    if (url.endsWith('/logout')) return new Response(null, { status: 204 })
    if (url.endsWith('/notifications')) return Response.json([])
    if (url.endsWith('/me')) return Response.json({ id: 1, name: 'Asha', email: 'a@b.co', team: 'T', timezone: 'Asia/Kolkata' })
    return Response.json({ items: [], next_cursor: null })
  })
  const client = new QueryClient()
  render(<QueryClientProvider client={client}><MemoryRouter><App /></MemoryRouter></QueryClientProvider>)
  await screen.findByText(/No open tasks/)
  fireEvent.click(screen.getByRole('button', { name: 'Sign out' }))
  expect(await screen.findByRole('heading', { name: 'Sign in' })).toBeInTheDocument()
  expect(client.getQueryCache().getAll().map((query) => query.queryKey)).toEqual([['me']])
})
