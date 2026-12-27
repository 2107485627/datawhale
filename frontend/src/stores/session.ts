import { defineStore } from 'pinia'
import * as authApi from '@/api/auth'
import { useSignupStore } from './signup'

export const useSessionStore = defineStore('session', {
  state: () => ({
    username: '',
    nickname: '',
    role: '',
    ready: false,
  }),

  actions: {
    async restore() {
      const user = await authApi.getCurrentUser()
      this.username = user?.username || ''
      this.nickname = user?.nickname || ''
      this.role = user?.role || ''
      this.ready = true
    },

    async login(username: string, password: string) {
      const user = await authApi.login(username, password)
      this.username = user.username
      this.nickname = user.nickname
      this.role = user.role
      this.ready = true
    },

    async logout() {
      await authApi.logout()
      this.$reset()
      useSignupStore().$reset()
    },
  },
})
