import { request } from './client'

export interface User { id: number; name: string; email: string; team: string; timezone: string }
export interface LoginData { email: string; password: string }
export interface SignupData extends LoginData { name: string; team_code: string }

export const login = (data: LoginData) => request<User>('POST', '/auth/login', data)
export const signup = (data: SignupData) => request<User>('POST', '/auth/signup', data)
export const logout = () => request<void>('POST', '/auth/logout')
export const getMe = () => request<User>('GET', '/auth/me')
export const getUsers = () => request<User[]>('GET', '/users')
