import { defineStore } from 'pinia'
import { getMySignups, submitSignup, withdrawSignup } from '@/api/signup'
import type { MySignup, SignupForm } from '@/api/types'
import { useNotificationStore } from './notification'

export const useSignupStore = defineStore('signup', {
  state: () => ({
    records: [] as MySignup[],
  }),

  actions: {
    async load() {
      this.records = await getMySignups()
    },

    hasActive(activityId: number) {
      return this.records.some(item =>
        item.activityId === activityId && (item.status === 'pending' || item.status === 'approved')
      )
    },

    async submit(activityId: number, form: SignupForm) {
      await submitSignup(activityId, form)
      useNotificationStore().load()
    },

    async withdraw(id: number) {
      await withdrawSignup(id)
      await this.load()
    },
  },
})
