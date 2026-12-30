import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { getMe, getUsers, login, logout, signup, type LoginData, type SignupData } from '../../api/auth'
import { ApiError } from '../../api/client'

export function useMe() {
  return useQuery({
    queryKey: ['me'],
    queryFn: () => getMe().catch((error) => {
      if (error instanceof ApiError && error.status === 401) return null
      throw error
    }),
    staleTime: Infinity,
  })
}

export const useUsers = () => useQuery({ queryKey: ['users'], queryFn: getUsers, staleTime: 60_000 })

export function useEnter() {
  const client = useQueryClient()
  return useMutation({
    mutationFn: (data: LoginData | SignupData) => ('team_code' in data ? signup(data) : login(data)),
    onSuccess: (user) => client.setQueryData(['me'], user),
  })
}

export function useLogout() {
  const client = useQueryClient()
  return useMutation({
    mutationFn: logout,
    onSuccess: () => {
      client.clear() // the next person on this computer must not see cached emails
      client.setQueryData(['me'], null)
    },
  })
}
