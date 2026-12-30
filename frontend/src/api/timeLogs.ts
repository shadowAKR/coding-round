import { request } from './client'

export interface TimeLog {
  id: number
  task_id: number
  subject: string
  user_id: number
  user_name: string
  work_date: string
  minutes: number
  note: string
}
export interface TimeLogData { work_date: string; minutes: number; note: string }
export interface TaskTime { total_minutes: number; items: TimeLog[] }
export interface MyTime { days: { work_date: string; total_minutes: number; items: TimeLog[] }[] }

export const getTaskTime = (taskId: number) => request<TaskTime>('GET', `/tasks/${taskId}/time-logs`)
export const getMyTime = () => request<MyTime>('GET', '/time-logs/mine')
export const addTimeLog = (taskId: number, data: TimeLogData) => request<TimeLog>('POST', `/tasks/${taskId}/time-logs`, data)
export const changeTimeLog = (id: number, data: TimeLogData) => request<TimeLog>('PATCH', `/time-logs/${id}`, data)
export const deleteTimeLog = (id: number) => request<void>('DELETE', `/time-logs/${id}`)
