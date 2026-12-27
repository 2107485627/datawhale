const images = ['/robot.svg', '/planet.svg', '/book.svg', '/rocket.svg']

export function courseImage(id: number) {
  return images[id - 1] || '/book.svg'
}

export function roleName(type: string) {
  return type === 'professional' ? '专业助教' : '运营助教'
}

export const signupStatus: Record<string, string> = {
  pending: '待审核', approved: '已通过', rejected: '已拒绝', withdrawn: '已撤回',
}

export const activityStatus: Record<string, string> = {
  open: '报名中', closed: '已截止', ended: '已结束',
}

export function dateText(value: string) {
  return new Date(value).toLocaleDateString('zh-CN', { timeZone: 'Asia/Shanghai' })
}

export function timeText(value: string) {
  return new Date(value).toLocaleString('zh-CN', { timeZone: 'Asia/Shanghai', hour12: false })
}
