import { defineStore } from 'pinia'
import { getNotifications, markAllRead } from '@/api/notification'
import { errorText } from '@/api/request'
import type { NotificationItem } from '@/api/types'

export const useNotificationStore = defineStore('notification', {
  state: () => ({
    items: [] as NotificationItem[],
    loading: false,
    error: '',
    requestId: 0,
  }),

  getters: {
    unreadCount(state) {
      return state.items.filter(item => !item.isRead).length
    },
  },

  actions: {
    async load(readAll = false) {
      // 切换账号或再次刷新后，忽略上一次请求的结果。
      const id = ++this.requestId
      this.loading = true
      this.error = ''
      try {
        if (readAll) await markAllRead()
        const items = await getNotifications()
        if (id === this.requestId) this.items = items
      } catch (error) {
        if (id === this.requestId) this.error = errorText(error)
      } finally {
        if (id === this.requestId) this.loading = false
      }
    },

    clear() {
      this.requestId++
      this.items = []
      this.loading = false
      this.error = ''
    },
  },
})
