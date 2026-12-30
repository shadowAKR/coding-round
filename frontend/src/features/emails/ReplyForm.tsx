import { useMutation, useQueryClient } from '@tanstack/react-query'
import { useRef, useState, type FormEvent } from 'react'
import { ApiError } from '../../api/client'
import { replyToTask } from '../../api/tasks'
import { Button } from '../../components/ui/Button'
import { inputStyle } from '../../components/ui/Field'
import { Notice } from '../../components/ui/Notice'
import { newId } from '../../lib/id'
import { check } from '../../lib/validation'

export function ReplyForm({ taskId }: { taskId: number }) {
  const client = useQueryClient()
  const [body, setBody] = useState('')
  const [found, setFound] = useState<string>()
  // One id per reply: sending it again after a lost connection does not save it twice
  const attempt = useRef({ id: newId(), body: '' })
  const send = useMutation({
    mutationFn: (text: string) => {
      if (attempt.current.body !== text) attempt.current = { id: newId(), body: text }
      return replyToTask(taskId, attempt.current.id, text)
    },
    onSuccess: () => {
      attempt.current = { id: newId(), body: '' }
      setBody('')
    },
    onSettled: () => Promise.all([
      client.invalidateQueries({ queryKey: ['task', taskId] }),
      client.invalidateQueries({ queryKey: ['tasks'] }),
    ]),
  })
  const problem = found ?? (send.error instanceof ApiError ? send.error.fields.body : undefined)

  function submit(event: FormEvent) {
    event.preventDefault()
    const wrong = check('reply', body)
    setFound(wrong)
    send.reset()
    if (!wrong && !send.isPending) send.mutate(body.trim())
  }

  return (
    <form noValidate onSubmit={submit} className="space-y-2 rounded border border-line bg-white p-4 text-sm">
      <label htmlFor="reply" className="text-lg font-bold">Reply</label>
      <textarea
        id="reply" rows={3} value={body} disabled={send.isPending} onChange={(event) => setBody(event.target.value)}
        aria-invalid={problem ? true : undefined} aria-describedby={problem ? 'reply-problem' : 'reply-hint'}
        className={`block w-full resize-y text-base md:text-sm ${inputStyle}`}
      />
      {problem && <p id="reply-problem" role="alert" className="font-semibold text-alarm">{problem}</p>}
      {send.error && !problem && <Notice onClose={() => send.reset()}>{send.error.message}</Notice>}
      <div className="flex items-center justify-between gap-3">
        <p id="reply-hint" className="text-muted">Saved in this conversation. It is not emailed, because no mail server is connected.</p>
        <Button look="primary" type="submit" disabled={send.isPending} className="shrink-0">Save reply</Button>
      </div>
    </form>
  )
}
