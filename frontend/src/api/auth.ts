import { request } from './request'
import type { User } from './types'

export async function login(username: string, password: string) {
  const response = await request.post<User>('/auth/login', { username, password })
  return response.data
}

export async function getCurrentUser() {
  const response = await request.get<User>('/auth/me', {
    validateStatus: status => status === 200 || status === 401,
  })
  return response.status === 401 ? null : response.data
}

export async function logout() {
  // 会话已经过期时，前端仍需要清空本地登录状态。
  await request.post('/auth/logout', {}, {
    validateStatus: status => status === 204 || status === 401,
  })
}
