import type { FormEvent } from 'react'
import type { TimeLog } from '../../api/timeLogs'
import { Button } from '../../components/ui/Button'
import { Field } from '../../components/ui/Field'
import { Notice } from '../../components/ui/Notice'
import { today } from '../../lib/format'
import { useSaveTimeLog } from './useTimeLogs'

export function TimeLogForm({ taskId, entry, onDone }: { taskId: number; entry?: TimeLog; onDone?: () => void }) {
  const save = useSaveTimeLog(taskId, entry?.id)

  function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    const form = event.currentTarget
    const values = new FormData(form)
    save.mutate(
      { work_date: String(values.get('work_date')), minutes: Number(values.get('minutes')), note: String(values.get('note')).trim() },
      { onSuccess: () => { form.reset(); onDone?.() } },
    )
  }

  return (
    <form onSubmit={submit} className="space-y-3 border-t border-line py-3" aria-label={entry ? 'Change time entry' : 'Add time'}>
      <div className="flex flex-wrap items-end gap-3">
        <Field label="Day" name="work_date" type="date" required defaultValue={entry?.work_date ?? today()} className="w-40" />
        <Field label="Minutes" name="minutes" type="number" inputMode="numeric" min={1} max={1440} step={1} required defaultValue={entry?.minutes} className="w-24" />
        <Field label="Note" name="note" maxLength={500} defaultValue={entry?.note} className="min-w-44 flex-1" />
        <div className="flex gap-2">
          <Button look="primary" type="submit" disabled={save.isPending}>{entry ? 'Save' : 'Add time'}</Button>
          {entry && <Button onClick={onDone}>Cancel</Button>}
        </div>
      </div>
      {save.error && <Notice onClose={() => save.reset()}>{save.error.message}</Notice>}
    </form>
  )
}
