export type User = {
  id: number
  username: string
  nickname: string
  role: 'learner' | 'admin'
}

export type NotificationItem = {
  id: number
  title: string
  content: string
  isRead: boolean
  createdAt: string
}

export type Activity = {
  id: number
  title: string
  version: number
  applyDeadline: string
  startAt: string
  endAt: string
  roles: { id: number, type: string, capacity: number, remaining: number }[]
}

export type Workbench = {
  activityId: number
  title: string
  roleType: string
}

export type SignupForm = {
  roleId: number
  name: string
  wechat: string
  identity: string
  school: string
}

type Signup = {
  id: number
  activityId: number
  title: string
  roleType: string
  status: string
  appliedAt: string
}

export type MySignup = Signup & {
  isOpen: boolean
  canWithdraw: boolean
  canWorkbench: boolean
}

export type AdminSignup = Signup & {
  username: string
  name: string
  wechat: string
  school: string
  identity: string
  remaining: number
  ended: boolean
}

export type Stats = {
  activityId: number
  title: string
  status: string
  active: number
  pending: number
  approved: number
  dailyTrend: { date: string; count: number }[]
}
