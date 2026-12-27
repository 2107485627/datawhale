import { request } from './request'
import type { MySignup, SignupForm } from './types'

export async function getMySignups() {
  const response = await request.get<MySignup[]>('/me/applications')
  return response.data
}

export async function submitSignup(activityId: number, form: SignupForm) {
  await request.post(`/activities/${activityId}/applications`, form)
}

export async function withdrawSignup(id: number) {
  await request.post(`/applications/${id}/withdraw`, {})
}
