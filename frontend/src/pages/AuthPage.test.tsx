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

test('shows what is wrong next to each field and sends nothing', () => {
  const fetch = vi.fn()
  vi.stubGlobal('fetch', fetch)
  show('signup')
  fireEvent.change(screen.getByLabelText('Email'), { target: { value: 'asha@team' } })
  fireEvent.click(screen.getByRole('button', { name: 'Create account' }))
  expect(screen.getAllByRole('alert').map((alert) => alert.textContent)).toEqual([
    'Enter your name, up to 80 characters.', 'Enter a valid email address.',
    'Use 8 to 200 characters for the password.', 'Enter the team code.',
  ])
  expect(screen.getByLabelText('Email')).toHaveAttribute('aria-invalid', 'true')
  expect(fetch).not.toHaveBeenCalled()
})

test('shows a problem that only the API found next to its field', async () => {
  vi.stubGlobal('fetch', async () => new Response(
    JSON.stringify({ detail: 'x', errors: [{ field: 'email', message: 'Enter a valid email address.' }] }), { status: 422 }))
  show('login')
  fireEvent.change(screen.getByLabelText('Email'), { target: { value: 'a@b.co' } })
  fireEvent.change(screen.getByLabelText('Password'), { target: { value: 'secret' } })
  fireEvent.click(screen.getByRole('button', { name: 'Sign in' }))
  expect(await screen.findByRole('alert')).toHaveTextContent('Enter a valid email address.')
})
