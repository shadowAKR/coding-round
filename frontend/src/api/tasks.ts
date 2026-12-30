import { request } from './client'

export type View = 'open' | 'mine' | 'unassigned' | 'new_replies' | 'done' | 'all'

export interface Task {
  id: number
  subject: string
  sender: string
  status: 'open' | 'done'
  assignee_id: number | null
  assignee_name: string | null
  version: number
  has_new_reply: boolean
  email_count: number
  last_email_at: string
  due_at: string | null
}
export interface Email {
  id: number
  external_id: string
  from_address: string
  subject: string
  text: string | null
  html: string | null
  sent_at: string
  author_id: number | null
}
export interface TaskEvent {
  id: number
  kind: string
  actor_name: string | null
  details: Record<string, string | number | null>
  created_at: string
}
export interface TaskDetail extends Task { emails: Email[]; events: TaskEvent[] }
export interface TaskPage { items: Task[]; next_cursor: string | null }
export interface TaskChange { status?: 'open' | 'done'; assignee_id?: number | null; has_new_reply?: false; due_at?: string | null }

export function getTasks(view: View, q: string, cursor: string | null) {
  const params = new URLSearchParams({ view, q })
  if (cursor) params.set('cursor', cursor)
  return request<TaskPage>('GET', `/tasks?${params}`)
}
export const getTask = (id: number, emails: number) => request<TaskDetail>('GET', `/tasks/${id}?emails=${emails}`)
export const takeTask = (id: number) => request<Task>('POST', `/tasks/${id}/take`)
export const changeTask = (id: number, version: number, change: TaskChange) =>
  request<Task>('PATCH', `/tasks/${id}`, { version, ...change })
export const replyToTask = (id: number, replyId: string, body: string) =>
  request<void>('POST', `/tasks/${id}/reply`, { id: replyId, body })
