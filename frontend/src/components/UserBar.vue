<script setup lang="ts">
import { errorText } from '@/api/request'
import { useRouter } from 'vue-router'
import { useSessionStore } from '@/stores/session'
import Notification from './Notification.vue'

const router = useRouter()
const session = useSessionStore()

async function logout() {
  try {
    await session.logout()
    router.replace('/login')
  } catch (error) {
    alert(errorText(error))
  }
}
</script>

<template>
  <div v-if="session.username" class="user">
    <Notification v-if="session.role === 'learner'" />
    <img :src="session.role === 'admin' ? '/admin-avatar.svg' : '/avatar.svg'" alt="">
    <span>{{ session.nickname }}</span>
    <button type="button" aria-label="退出登录" title="退出登录" @click="logout">
      <svg viewBox="0 0 24 24" aria-hidden="true">
        <path d="M10 4H5Q3 4 3 6V18Q3 20 5 20H10M10 12H21M16 7L21 12L16 17"/>
      </svg>
      <span>退出登录</span>
    </button>
  </div>
  <RouterLink v-else to="/login">登录</RouterLink>
</template>

<style scoped>
button {
  padding-left: 16px;
  margin-left: 6px;
  border-left: 1px solid #dce2ee;
  font-size: 14px;
  font-weight: 400;
  color: #64748c;
  gap: 5px;
}

svg {
  fill: none;
  stroke: currentColor;
  stroke-width: 1.8;
  stroke-linecap: round;
  stroke-linejoin: round;
}

a, button:hover {
  color: #215eea;
  text-decoration: none;
}

a {
  margin-left: auto;
  font-weight: 600;
}

@media (max-width: 680px) {
  .user {
    gap: 4px;
  }

  a, button {
    margin: 0;
    padding: 0;
    border: none;
  }

  button {
    width: 34px;
    height: 40px;
  }

  .user img {
    display: none;
  }

  svg {
    width: 20px;
    height: 20px;
  }
}
</style>
