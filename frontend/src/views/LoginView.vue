<script setup lang="ts">
import { ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { errorText } from '@/api/request'
import { useSessionStore } from '@/stores/session'

const router = useRouter()
const route = useRoute()
const session = useSessionStore()

const username = ref('')
const password = ref('')
const showPassword = ref(false)
const error = ref('')
const loading = ref(false)

async function login() {
  error.value = ''
  loading.value = true
  try {
    await session.login(username.value, password.value)
    if (session.role === 'admin') {
      router.replace({ name: 'admin-signups' })
    } else {
      router.replace({ path: '/activities', query: { apply: route.query.apply } })
    }
  } catch (reason) {
    error.value = errorText(reason)
  } finally {
    loading.value = false
  }
}
</script>

<template>
  <main class="login">
    <section class="panel">
      <div class="intro">
        <h1>组队学习<span>助教招募</span></h1>
        <p>分享你的经验，和更多同学一起成长。</p>
      </div>

      <form @submit.prevent="login" @input="error = ''">
        <h2>欢迎回来</h2>
        <p>请使用演示账号登录</p>
        <label for="username">用户名</label>
        <div class="field">
          <img src="/username.svg" alt="">
          <input id="username" v-model.trim="username" name="username" type="text"
            autocomplete="username" placeholder="请输入用户名" required>
        </div>
        <label for="password">密码</label>
        <div class="field">
          <img src="/lock.svg" alt="">
          <input id="password" v-model="password" name="password" :type="showPassword ? 'text' : 'password'"
            autocomplete="current-password" placeholder="请输入密码" required>
          <button type="button" class="eye" :aria-label="showPassword ? '隐藏密码' : '显示密码'"
            @click="showPassword = !showPassword">
            <svg viewBox="0 0 24 24" aria-hidden="true">
              <path d="M2 12Q12 -3 22 12Q12 27 2 12Z"/>
              <circle cx="12" cy="12" r="3"/>
              <path v-if="!showPassword" d="M3 3L21 21"/>
            </svg>
          </button>
        </div>
        <p class="error" role="alert">{{ error }}</p>
        <button class="primary" :disabled="loading">{{ loading ? '登录中…' : '登录' }}</button>
      </form>
    </section>
  </main>
</template>

<style scoped src="../styles/login.css"></style>
