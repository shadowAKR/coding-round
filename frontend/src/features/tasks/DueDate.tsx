import { useState, type FormEvent } from 'react'
import { Button } from '../../components/ui/Button'
import { inputStyle } from '../../components/ui/Field'
import { toLocalInput } from '../../lib/format'
import { checkDue } from '../../lib/validation'

export function DueDate({ dueAt, busy, onChange }: { dueAt: string | null; busy: boolean; onChange: (due: string | null) => void }) {
  const [problem, setProblem] = useState<string>()

  function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    const value = String(new FormData(event.currentTarget).get('due_at') ?? '')
    const wrong = checkDue(value)
    setProblem(wrong)
    if (!wrong) onChange(new Date(value).toISOString())
  }

  return (
    // The key fills in the new date when somebody else changes it
    <form key={dueAt} noValidate onSubmit={submit} className="flex flex-wrap items-center gap-2 text-sm">
      <label className="flex items-center gap-2">
        <span className="text-muted">Due</span>
        <input
          type="datetime-local" name="due_at" defaultValue={dueAt ? toLocalInput(dueAt) : ''}
          aria-invalid={problem ? true : undefined} aria-describedby={problem && 'due-problem'} className={inputStyle}
        />
      </label>
      <Button type="submit" disabled={busy}>Set due date</Button>
      {dueAt && <Button look="link" disabled={busy} onClick={() => { setProblem(undefined); onChange(null) }}>Remove due date</Button>}
      {problem && <p id="due-problem" role="alert" className="w-full font-semibold text-alarm">{problem}</p>}
    </form>
  )
}
