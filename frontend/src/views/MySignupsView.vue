<script setup lang="ts">
import { ref, watch } from 'vue'
import { errorText } from '@/api/request'
import { courseImage, roleName, signupStatus, timeText } from '@/utils/format'
import { useRouter } from 'vue-router'
import { useSignupStore } from '@/stores/signup'
import { useNotificationStore } from '@/stores/notification'

const router = useRouter()
const signup = useSignupStore()
const notifications = useNotificationStore()

const loading = ref(true)
const error = ref('')

async function load() {
  loading.value = true
  error.value = ''
  try {
    await signup.load()
  } catch (reason) {
    error.value = errorText(reason)
  } finally {
    loading.value = false
  }
}

async function withdraw(id: number) {
  if (!confirm('确定撤回这条报名吗？撤回后可以重新报名。')) return
  try {
    await signup.withdraw(id)
  } catch (reason) {
    alert(errorText(reason))
    await load()
  }
}

// 进入页面或收到新通知时，更新报名状态和助教平台入口。
watch(() => notifications.items[0]?.id, load, { immediate: true })
</script>

<template>
  <main class="container">
    <h1 class="my-title">我的报名</h1>
    <p v-if="loading" class="info">正在加载报名记录…</p>
    <p v-else-if="error" class="notice" role="alert">{{ error }} <button @click="load">重试</button></p>
    <div v-else-if="signup.records.length === 0" class="empty">
      <img src="/whale.svg" alt="">
      <p>还没有报名记录</p>
      <button class="primary" @click="router.push('/activities')">浏览招募活动</button>
    </div>

    <article v-for="item in signup.records" v-show="!loading && !error" :key="item.id" class="record">
      <div class="course">
        <img :src="courseImage(item.activityId)" alt="">
        <div>
          <h3>{{ item.title }}</h3>
          <p class="info">{{ roleName(item.roleType) }}</p>
        </div>
        <span class="badge" :class="item.status">{{ signupStatus[item.status] }}</span>
      </div>
      <div class="actions">
        <p class="info">报名时间　{{ timeText(item.appliedAt) }}</p>
        <button v-if="item.canWithdraw" class="secondary" @click="withdraw(item.id)">撤回报名</button>
        <button v-else-if="item.canWorkbench" class="primary"
          @click="router.push({ name: 'workbench', params: { id: item.activityId } })">助教平台</button>
        <button v-else-if="item.isOpen && !signup.hasActive(item.activityId)" class="secondary"
          @click="router.push({ path: '/activities', query: { apply: item.activityId } })">重新报名</button>
      </div>
    </article>
  </main>
</template>

<style scoped>
.empty {
  text-align: center;
  padding: 80px 0;
  color: #66748c;
}

.empty img {
  width: 90px;
}

.empty p {
  margin: 12px 0 24px;
}

.record {
  margin-bottom: 18px;
}

.record .actions {
  border-top: 1px solid #edf0f6;
  padding-top: 18px;
  margin-top: 18px;
}

.pending {
  color: #a7650a;
  background: #fff3d9;
}
.approved {
  color: #07865a;
  background: #e6f8f0;
}

.rejected {
  color: #be4148;
  background: #fff0f0;
}
</style>
