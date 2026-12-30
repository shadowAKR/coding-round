import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { fireEvent, render, screen } from '@testing-library/react'
import { MemoryRouter } from 'react-router-dom'
import { expect, test, vi } from 'vitest'
import { AuthPage } from './AuthPage'

const show = (mode: 'login' | 'signup') => render(
  <QueryClientProvider client={new QueryClient()}><MemoryRouter><AuthPage mode={mode} /></MemoryRouter></QueryClientProvider>,
)

test('sign-up asks for the team code and shows why it was refused', async () => {
  const fetch = vi.fn(async () => new Response(JSON.stringify({ detail: 'The team code is not right.' }), { status: 403 }))
  vi.stubGlobal('fetch', fetch)
  show('signup')
  for (const [label, value] of [['Name', 'Asha'], ['Email', 'a@b.co'], [/Password/, 'long enough'], [/Team code/, 'guess']] as const) {
    fireEvent.change(screen.getByLabelText(label), { target: { value } })
  }
  fireEvent.click(screen.getByRole('button', { name: 'Create account' }))
  expect(await screen.findByRole('alert')).toHaveTextContent('The team code is not right.')
  expect(fetch).toHaveBeenCalledWith('/api/auth/signup', expect.anything())
})

test('sign-in does not ask for a team code', () => {
  show('login')
  expect(screen.queryByLabelText(/Team code/)).toBeNull()
})
