import { request } from './request'
import type { Activity, Workbench } from './types'

export async function getActivities() {
  const response = await request.get<Activity[]>('/activities')
  return response.data
}

export async function getWorkbench(activityId: number) {
  const response = await request.get<Workbench>(`/activities/${activityId}/workbench`)
  return response.data
}
