import axios from 'axios'

export const request = axios.create({
  baseURL: '/api',
  timeout: 10000,
  withCredentials: true,
})

// 退出登录和全部已读成功时返回 204，其余响应应为 JSON。
request.interceptors.response.use(response => {
  const contentType = String(response.headers['content-type'] || '')
  if (response.status !== 204 && !contentType.includes('application/json')) {
    throw new Error('后端服务暂时不可用，请稍后重试')
  }
  return response
})

export function errorText(error: unknown) {
  if (axios.isAxiosError(error)) {
    if (error.code === 'ECONNABORTED' || error.code === 'ETIMEDOUT') return '请求超时，请稍后重试'
    if (!error.response) return '连接失败，请检查后端服务'
    return error.response.data?.message || '后端服务暂时不可用，请稍后重试'
  }
  return error instanceof Error ? error.message : '请求失败，请稍后重试'
}
