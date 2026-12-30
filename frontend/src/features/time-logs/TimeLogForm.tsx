import { useState, type FormEvent } from 'react'
import type { TimeLog } from '../../api/timeLogs'
import { Button } from '../../components/ui/Button'
import { Field } from '../../components/ui/Field'
import { Notice } from '../../components/ui/Notice'
import { ApiError } from '../../api/client'
import { today } from '../../lib/format'
import { checkAll, type Problems } from '../../lib/validation'
import { useMe } from '../auth/useAuth'
import { useSaveTimeLog } from './useTimeLogs'

export function TimeLogForm({ taskId, entry, onDone }: { taskId: number; entry?: TimeLog; onDone?: () => void }) {
  const save = useSaveTimeLog(taskId, entry?.id)
  const { data: me } = useMe()
  const lastDay = today(me?.timezone)
  const [found, setFound] = useState<Problems>({})
  const refused: Problems = save.error instanceof ApiError ? save.error.fields : {}
  const problems = { ...refused, ...found }

  function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    const form = event.currentTarget
    const values = new FormData(form)
    const value = (name: string) => String(values.get(name) ?? '')
    const wrong = checkAll({ work_date: value('work_date'), minutes: value('minutes'), note: value('note') }, lastDay)
    setFound(wrong)
    save.reset()
    if (Object.keys(wrong).length > 0) return
    save.mutate(
      { work_date: value('work_date'), minutes: Number(value('minutes')), note: value('note').trim() },
      { onSuccess: () => { form.reset(); onDone?.() } },
    )
  }

  return (
    <form noValidate onSubmit={submit} className="space-y-3 border-t border-line py-3" aria-label={entry ? 'Change time entry' : 'Add time'}>
      <div className="flex flex-wrap items-start gap-3">
        <Field label="Day" name="work_date" type="date" required max={lastDay} error={problems.work_date} defaultValue={entry?.work_date ?? lastDay} className="w-40" />
        <Field label="Minutes" name="minutes" type="number" inputMode="numeric" required error={problems.minutes} defaultValue={entry?.minutes} className="w-24" />
        <Field label="Note" name="note" error={problems.note} defaultValue={entry?.note} className="min-w-44 flex-1" />
        <div className="flex gap-2 pt-6">
          <Button look="primary" type="submit" disabled={save.isPending}>{entry ? 'Save' : 'Add time'}</Button>
          {entry && <Button onClick={onDone}>Cancel</Button>}
        </div>
      </div>
      {save.error && Object.keys(refused).length === 0 && <Notice onClose={() => save.reset()}>{save.error.message}</Notice>}
    </form>
  )
}
