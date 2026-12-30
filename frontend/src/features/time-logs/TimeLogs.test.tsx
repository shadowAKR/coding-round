import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { fireEvent, render, screen } from '@testing-library/react'
import { expect, test, vi } from 'vitest'
import { today } from '../../lib/format'
import { TimeLogs } from './TimeLogs'

const entry = { id: 1, task_id: 7, subject: 'Printer', user_id: 3, user_name: 'Ravi', work_date: '2026-12-29', minutes: 65, note: 'Checked cable' }

function show(assigneeId: number, post: [number, unknown] = [201, entry]) {
  const fetch = vi.fn(async (url: string, init: RequestInit = {}) => {
    if (init.method === 'POST') return new Response(JSON.stringify(post[1]), { status: post[0] })
    const body = url.endsWith('/auth/me') ? { id: 2, name: 'Asha', email: 'a@b.co', team: 'T' } : { total_minutes: 65, items: [entry] }
    return new Response(JSON.stringify(body))
  })
  vi.stubGlobal('fetch', fetch)
  render(<QueryClientProvider client={new QueryClient()}><TimeLogs taskId={7} assigneeId={assigneeId} /></QueryClientProvider>)
  return fetch
}

async function add() {
  fireEvent.change(await screen.findByLabelText('Minutes'), { target: { value: '45' } })
  fireEvent.change(screen.getByLabelText('Note'), { target: { value: 'Replaced the cable' } })
  fireEvent.click(screen.getByRole('button', { name: 'Add time' }))
}

test('adds time for today', async () => {
  const fetch = show(2)
  await add()
  await vi.waitFor(() => expect(fetch).toHaveBeenCalledWith('/api/tasks/7/time-logs', expect.objectContaining({
    method: 'POST', body: JSON.stringify({ work_date: today(), minutes: 45, note: 'Replaced the cable' }),
  })))
  await vi.waitFor(() => expect(screen.getByLabelText('Minutes')).toHaveValue(null))
})

test('shows why an entry was refused and keeps what was typed', async () => {
  show(2, [403, { detail: 'Only the person who has this task can add time.' }])
  await add()
  expect(await screen.findByRole('alert')).toHaveTextContent('Only the person who has this task can add time.')
  expect(screen.getByLabelText('Minutes')).toHaveValue(45)
})

test('others see the entries but cannot add or change them', async () => {
  show(3)
  expect(await screen.findByText('Checked cable')).toBeInTheDocument()
  expect(screen.queryByRole('button')).toBeNull()
})

test('a wrong entry is explained and not sent', async () => {
  const fetch = show(2)
  fireEvent.change(await screen.findByLabelText('Day'), { target: { value: '2999-01-01' } })
  fireEvent.change(screen.getByLabelText('Minutes'), { target: { value: '1441' } })
  fireEvent.click(screen.getByRole('button', { name: 'Add time' }))
  expect(screen.getAllByRole('alert').map((alert) => alert.textContent)).toEqual([
    'Choose today or an earlier day.', 'Enter whole minutes from 1 to 1440.',
  ])
  expect(fetch.mock.calls.some(([, init]) => init?.method === 'POST')).toBe(false)
})
