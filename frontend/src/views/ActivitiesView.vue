<script setup lang="ts">
import { onMounted, ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import SignupDialog from '@/components/SignupDialog.vue'
import { getActivities } from '@/api/activities'
import { errorText } from '@/api/request'
import type { Activity } from '@/api/types'
import { courseImage, dateText, timeText, roleName } from '@/utils/format'
import { useSignupStore } from '@/stores/signup'
import { useSessionStore } from '@/stores/session'

const router = useRouter()
const route = useRoute()
const session = useSessionStore()
const signup = useSignupStore()
const icons = '/icons.svg'
const activities = ref<Activity[]>([])
const selected = ref<Activity>()
const loading = ref(true)
const error = ref('')

function openForm(activity: Activity) {
  if (!session.username) {
    router.push({ path: '/login', query: { apply: activity.id } })
    return
  }
  selected.value = activity
}

async function load() {
  loading.value = true
  error.value = ''
  try {
    activities.value = await getActivities()
    if (session.username) await signup.load()
    // 登录后和改报时按活动编号找回报名表，列表顺序变化也不会选错。
    if (route.query.apply && session.username) {
      const activity = activities.value.find(item => item.id === Number(route.query.apply))
      if (activity && !signup.hasActive(activity.id)) selected.value = activity
      if (!activity) error.value = '该活动已停止报名'
      router.replace('/activities')
    }
  } catch (reason) {
    error.value = errorText(reason)
  } finally {
    loading.value = false
  }
}

onMounted(load)
</script>

<template>
  <main class="container">
    <section class="banner">
      <h1>组队学习<span>助教招募</span></h1>
      <p>分享你的经验，<br>和更多同学一起成长。</p>
    </section>

    <h2>招募活动 <span class="count">{{ activities.length }}</span></h2>
    <p v-if="loading" class="info">正在加载活动…</p>
    <p v-else-if="error" class="notice" role="alert">{{ error }} <button @click="load">重试</button></p>
    <p v-else-if="!activities.length" class="empty">暂时没有正在招募的活动</p>
    <div v-else class="cards">
      <article v-for="activity in activities" :key="activity.id">
        <div class="course">
          <img :src="courseImage(activity.id)" alt="">
          <div>
            <h3>{{ activity.title }}</h3>
            <p class="info">
              <svg><use :href="icons + '#calendar'" /></svg>
              {{ dateText(activity.startAt) }} – {{ dateText(activity.endAt) }}
            </p>
          </div>
          <span class="badge open">报名中</span>
        </div>

        <div class="roles">
          <div v-for="role in activity.roles" :key="role.id">
            <p><svg><use :href="icons + (role.type === 'professional' ? '#cap' : '#speaker')" /></svg>{{ roleName(role.type) }}</p>
            <p class="places">
              剩余 <strong :class="{ full: role.remaining === 0 }">{{ role.remaining }}</strong> / {{ role.capacity }}
            </p>
          </div>
        </div>

        <div class="actions">
          <p class="info">
            <svg><use :href="icons + '#clock'" /></svg>
            {{ timeText(activity.applyDeadline) }} 截止
          </p>
          <button v-if="signup.hasActive(activity.id)" class="secondary" @click="router.push({ name: 'my-signups' })">
            查看报名
          </button>
          <button v-else class="primary" @click="openForm(activity)">
            {{ session.username ? '立即报名' : '登录后报名' }} <svg><use :href="icons + '#arrow'" /></svg>
          </button>
        </div>
      </article>
    </div>
  </main>

  <SignupDialog v-if="selected" :activity="selected" @close="selected = undefined" />
</template>

<style scoped src="../styles/activities.css"></style>
