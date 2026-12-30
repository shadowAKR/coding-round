import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { fireEvent, render, screen } from '@testing-library/react'
import { MemoryRouter } from 'react-router-dom'
import { beforeEach, expect, test, vi } from 'vitest'
import { TaskView } from './TaskView'

const email = { id: 1, external_id: 'm1', from_address: 'jonas@example.com', subject: 'Printer', text: '<b>plain</b>', html: null, sent_at: '2026-12-30T09:00:00Z', author_id: null }
const task = {
  id: 7, subject: 'Printer', sender: 'jonas@example.com', status: 'open', assignee_id: null, assignee_name: null, version: 3,
  has_new_reply: false, email_count: 2, last_email_at: '2026-12-30T09:00:00Z', events: [], due_at: null,
  emails: [email, { ...email, id: 2, text: null, html: '<p>Hello</p>' }],
}
const calls: [string, string, unknown][] = []
let answers: Record<string, [number, unknown]>

beforeEach(() => {
  calls.length = 0
  answers = {}
  vi.stubGlobal('fetch', async (url: string, init: RequestInit = {}) => {
    const method = init.method ?? 'GET'
    calls.push([method, url, init.body && JSON.parse(String(init.body))])
    const [status, body] = answers[method] ?? [200, url.includes('/users') ? [{ id: 2, name: 'Ravi', email: 'r@x.y' }] : task]
    return new Response(JSON.stringify(body), { status })
  })
  render(
    <QueryClientProvider client={new QueryClient({ defaultOptions: { queries: { retry: false } } })}>
      <MemoryRouter><TaskView id={7} search="" /></MemoryRouter>
    </QueryClientProvider>,
  )
})

test('tells the person when someone else was faster', async () => {
  answers.POST = [409, { detail: 'Ravi already took this task.' }]
  fireEvent.click(await screen.findByText('Take'))
  expect(await screen.findByRole('alert')).toHaveTextContent('Ravi already took this task.')
})

test('sends the version the person saw', async () => {
  fireEvent.click(await screen.findByText('Mark as done'))
  await vi.waitFor(() => expect(calls).toContainEqual(['PATCH', '/api/tasks/7', { version: 3, status: 'done' }]))
})

test('shows plain text as text and HTML only in a locked frame', async () => {
  expect(await screen.findByText('<b>plain</b>')).toBeInTheDocument()
  const sandbox = screen.getByTitle('Email from jonas@example.com').getAttribute('sandbox')
  expect(sandbox).not.toBeNull()
  expect(sandbox).not.toMatch(/allow-scripts|allow-same-origin/)
})

test('a reply that failed is kept and sent again with the same id', async () => {
  answers.POST = [503, { detail: 'The database is not available.' }]
  fireEvent.change(await screen.findByLabelText('Reply'), { target: { value: ' On my way ' } })
  fireEvent.click(screen.getByText('Save reply'))
  expect(await screen.findByRole('alert')).toHaveTextContent('The database is not available.')
  expect(screen.getByLabelText('Reply')).toHaveValue(' On my way ')
  answers.POST = [201, {}]
  fireEvent.click(screen.getByText('Save reply'))
  await vi.waitFor(() => expect(screen.getByLabelText('Reply')).toHaveValue(''))
  const sent = calls.filter(([method]) => method === 'POST').map(([, , body]) => body)
  expect(sent).toHaveLength(2)
  expect(sent[0]).toMatchObject({ body: 'On my way' })
  expect(sent[1]).toEqual(sent[0])
})

test('an empty reply is explained and not sent', async () => {
  fireEvent.click(await screen.findByText('Save reply'))
  expect(screen.getByRole('alert')).toHaveTextContent('Write a reply')
  expect(calls.some(([method]) => method === 'POST')).toBe(false)
})

test('a due date must still be to come', async () => {
  const due = await screen.findByLabelText('Due')
  fireEvent.change(due, { target: { value: '2020-01-01T10:00' } })
  fireEvent.click(screen.getByText('Set due date'))
  expect(screen.getByRole('alert')).toHaveTextContent('Choose a time that is still to come.')
  fireEvent.change(due, { target: { value: '2099-01-01T10:00' } })
  fireEvent.click(screen.getByText('Set due date'))
  await vi.waitFor(() => expect(calls).toContainEqual(
    ['PATCH', '/api/tasks/7', { version: 3, due_at: new Date('2099-01-01T10:00').toISOString() }]))
})
