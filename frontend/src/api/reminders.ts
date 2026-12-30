import { request } from './client'

export interface Reminder { id: number; task_id: number; subject: string; due_at: string }

export const getReminders = () => request<Reminder[]>('GET', '/notifications')
export const markReminderSeen = (id: number) => request<void>('POST', `/notifications/${id}/seen`)
