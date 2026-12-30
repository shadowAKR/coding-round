import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { addTimeLog, changeTimeLog, deleteTimeLog, getMyTime, getTaskTime, type TimeLogData } from '../../api/timeLogs'

export const useTaskTime = (taskId: number) =>
  useQuery({ queryKey: ['time-logs', 'task', taskId], queryFn: () => getTaskTime(taskId) })

export const useMyTime = () => useQuery({ queryKey: ['time-logs', 'mine'], queryFn: getMyTime })

function useRefresh() {
  const client = useQueryClient()
  return () => client.invalidateQueries({ queryKey: ['time-logs'] })
}

/** Adds an entry to the task, or changes the entry when an id is given. */
export function useSaveTimeLog(taskId: number, id?: number) {
  const refresh = useRefresh()
  return useMutation({
    mutationFn: (data: TimeLogData) => (id ? changeTimeLog(id, data) : addTimeLog(taskId, data)),
    onSettled: refresh,
  })
}

export function useDeleteTimeLog() {
  const refresh = useRefresh()
  return useMutation({ mutationFn: deleteTimeLog, onSettled: refresh })
}
