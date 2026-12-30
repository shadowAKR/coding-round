import { useState, type FormEvent } from 'react'
import { Link } from 'react-router-dom'
import { Button } from '../components/ui/Button'
import { Field } from '../components/ui/Field'
import { Notice } from '../components/ui/Notice'
import { Stamp } from '../components/ui/Stamp'
import { ApiError } from '../api/client'
import { useEnter } from '../features/auth/useAuth'
import { checkAll, type Problems } from '../lib/validation'

export function AuthPage({ mode }: { mode: 'login' | 'signup' }) {
  const enter = useEnter()
  const joining = mode === 'signup'
  const [found, setFound] = useState<Problems>({})
  const refused: Problems = enter.error instanceof ApiError ? enter.error.fields : {}
  const problems = { ...refused, ...found }

  function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    const form = new FormData(event.currentTarget)
    const value = (name: string) => String(form.get(name) ?? '')
    const data = { email: value('email'), password: value('password') }
    const joiningData = { ...data, name: value('name'), team_code: value('team_code') }
    const wrong = joining
      ? checkAll({ name: joiningData.name, email: data.email, password: data.password, team_code: joiningData.team_code })
      : checkAll({ email: data.email, login_password: data.password })
    if (wrong.login_password) wrong.password = wrong.login_password
    setFound(wrong)
    enter.reset()
    if (Object.keys(wrong).length === 0) enter.mutate(joining ? joiningData : data)
  }

  return (
    <main className="grid min-h-dvh place-items-center bg-ink p-4">
      <form noValidate onSubmit={submit} className="w-full max-w-md space-y-4 rounded-md bg-white p-6 sm:p-8">
        <div className="flex items-start justify-between gap-4">
          <div>
            <p className="font-semibold text-post">Team Inbox</p>
            <h1 className="text-3xl font-bold tracking-tight">{joining ? 'Create your account' : 'Sign in'}</h1>
          </div>
          <Stamp name={null} />
        </div>
        {enter.error && Object.keys(refused).length === 0 && <Notice>{enter.error.message}</Notice>}
        {joining && <Field label="Name" name="name" autoComplete="name" required error={problems.name} />}
        <Field label="Email" name="email" type="email" autoComplete="email" required error={problems.email} />
        <Field
          label="Password" name="password" type="password" required error={problems.password}
          autoComplete={joining ? 'new-password' : 'current-password'} hint={joining ? 'At least 8 characters' : undefined}
        />
        {joining && <Field label="Team code" name="team_code" required autoComplete="off" error={problems.team_code} hint="A teammate can give you this code" />}
        <Button look="primary" type="submit" disabled={enter.isPending} className="w-full py-2.5">
          {joining ? 'Create account' : 'Sign in'}
        </Button>
        <p className="text-center text-sm">
          {joining ? 'Already have an account? ' : 'New to the team? '}
          <Link className="font-semibold text-post underline" to={joining ? '/login' : '/signup'} onClick={() => enter.reset()}>
            {joining ? 'Sign in' : 'Create account'}
          </Link>
        </p>
      </form>
    </main>
  )
}
