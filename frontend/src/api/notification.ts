import { request } from './request'
import type { NotificationItem } from './types'

export async function getNotifications() {
  const response = await request.get<NotificationItem[]>('/notifications')
  return response.data
}

export async function markAllRead() {
  await request.post('/notifications/read')
}
