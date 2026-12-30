import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { fireEvent, render, screen } from '@testing-library/react'
import { MemoryRouter } from 'react-router-dom'
import { expect, test, vi } from 'vitest'
import { Reminders } from './Reminders'

test('shows a reminder that opens the task, until it is dismissed', async () => {
  let reminders = [{ id: 4, task_id: 7, subject: 'Printer', due_at: '2099-01-01T10:00:00Z' }]
  vi.stubGlobal('fetch', async (url: string, init: RequestInit = {}) => {
    if (init.method === 'POST' && url === '/api/notifications/4/seen') {
      reminders = []
      return new Response(null, { status: 204 })
    }
    return Response.json(reminders)
  })
  render(<QueryClientProvider client={new QueryClient()}><MemoryRouter><Reminders /></MemoryRouter></QueryClientProvider>)
  expect(await screen.findByRole('link', { name: 'Printer' })).toHaveAttribute('href', '/tasks/7')
  expect(screen.getByRole('listitem')).toHaveTextContent('is due')
  fireEvent.click(screen.getByRole('button', { name: /Dismiss/ }))
  await vi.waitFor(() => expect(screen.queryByRole('listitem')).toBeNull())
})
