<script setup lang="ts">
import { ref, watch } from 'vue'
import { useRoute } from 'vue-router'
import { getWorkbench } from '@/api/activities'
import { errorText } from '@/api/request'
import type { Workbench } from '@/api/types'
import { courseImage, roleName } from '@/utils/format'

const route = useRoute()
const activity = ref<Workbench>()
const error = ref('')

async function load() {
  const id = route.params.id
  activity.value = undefined
  error.value = ''
  try {
    const result = await getWorkbench(Number(id))
    if (id === route.params.id) activity.value = result
  } catch (reason) {
    if (id === route.params.id) error.value = errorText(reason)
  }
}

watch(() => route.params.id, load, { immediate: true })
</script>

<template>
  <main class="container">
    <h1 class="my-title">助教平台</h1>
    <article v-if="activity" class="course">
      <img :src="courseImage(activity.activityId)" alt="">
      <div>
        <h3>{{ activity.title }}</h3>
        <p class="info">{{ roleName(activity.roleType) }}</p>
      </div>
    </article>
    <p v-else-if="error" class="empty notice" role="alert">{{ error }} <button @click="load">重试</button></p>
    <p v-else class="info">正在验证助教权限…</p>
  </main>
</template>
