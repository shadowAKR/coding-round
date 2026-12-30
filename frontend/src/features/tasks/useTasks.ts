import { keepPreviousData, useInfiniteQuery, useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { changeTask, getTask, getTasks, takeTask, type Task, type TaskChange, type View } from '../../api/tasks'

export function useTaskList(view: View, q: string) {
  return useInfiniteQuery({
    queryKey: ['tasks', view, q],
    queryFn: ({ pageParam }) => getTasks(view, q, pageParam),
    initialPageParam: null as string | null,
    getNextPageParam: (page) => page.next_cursor,
    placeholderData: keepPreviousData,
  })
}

export function useTask(id: number, emails: number) {
  return useQuery({
    queryKey: ['task', id, emails],
    queryFn: () => getTask(id, emails),
    placeholderData: (previous) => (previous?.id === id ? previous : undefined),
  })
}

export type Action = { kind: 'take' } | { kind: 'change'; version: number; change: TaskChange }

export function useTaskAction(id: number) {
  const client = useQueryClient()
  return useMutation({
    mutationFn: (action: Action): Promise<Task> =>
      action.kind === 'take' ? takeTask(id) : changeTask(id, action.version, action.change),
    // Also after an error: a conflict means this screen was out of date
    onSettled: () => Promise.all([
      client.invalidateQueries({ queryKey: ['task', id] }),
      client.invalidateQueries({ queryKey: ['tasks'] }),
    ]),
  })
}
