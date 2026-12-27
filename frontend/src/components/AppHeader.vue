<script setup lang="ts">
import { RouterLink, useRoute } from 'vue-router'
import { useSessionStore } from '@/stores/session'
import UserBar from './UserBar.vue'

const route = useRoute()
const session = useSessionStore()
</script>

<template>
  <header>
    <div class="container topbar">
      <div class="brand">
        <img src="/whale.svg" alt="">
        Datawhale
      </div>
      <RouterLink v-if="route.name === 'login'" class="browse" to="/activities">
        浏览招募活动 <span aria-hidden="true">→</span>
      </RouterLink>
      <template v-else>
        <nav v-if="session.role === 'admin'" aria-label="管理员导航">
          <RouterLink :to="{ name: 'admin-signups' }">报名审核</RouterLink>
        </nav>
        <nav v-else aria-label="学习者导航">
          <RouterLink to="/activities">招募活动</RouterLink>
          <RouterLink v-if="session.role === 'learner'" :to="{ name: 'my-signups' }">我的报名</RouterLink>
        </nav>
        <UserBar />
      </template>
    </div>
  </header>
</template>
