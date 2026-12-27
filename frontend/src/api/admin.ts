import { request } from './request'
import type { AdminSignup, Stats } from './types'

type SignupQuery = {
  page: number
  pageSize: number
  activityId?: string
  status?: string
}

export async function getStats() {
  const response = await request.get<Stats[]>('/admin/stats')
  return response.data
}

export async function getAdminSignups(params: SignupQuery) {
  const response = await request.get<{ items: AdminSignup[], total: number }>('/admin/applications', { params })
  return response.data
}

export function exportSignups(activityId: string, status: string) {
  // 只拼接筛选条件，交给浏览器直接下载 CSV。
  window.location.href = request.getUri({
    url: '/admin/applications/export',
    params: { activityId: activityId || undefined, status: status || undefined },
  })
}

export async function reviewSignup(id: number, action: 'approve' | 'reject') {
  await request.post(`/admin/applications/${id}/${action}`, {})
}
