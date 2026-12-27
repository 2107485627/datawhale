<script setup lang="ts">
import { onMounted, onUnmounted, ref } from 'vue'
import { useNotificationStore } from '@/stores/notification'
import { timeText } from '@/utils/format'

const notifications = useNotificationStore()
const box = ref<HTMLElement>()
const open = ref(false)
let timer: number

function toggle() {
  open.value = !open.value
  if (open.value) notifications.load()
}

function closeOutside(event: Event) {
  if (event.target instanceof Node && !box.value?.contains(event.target)) {
    open.value = false
  }
}

onMounted(() => {
  notifications.load()
  timer = window.setInterval(() => {
    if (!notifications.loading) notifications.load()
  }, 30000)
  document.addEventListener('click', closeOutside)
})

onUnmounted(() => {
  window.clearInterval(timer)
  document.removeEventListener('click', closeOutside)
  notifications.clear()
})
</script>

<template>
  <div ref="box" class="notifications" @keydown.esc="open = false">
    <button type="button" class="bell" title="消息通知" :aria-expanded="open"
      :aria-label="'消息通知，' + notifications.unreadCount + ' 条未读'" @click="toggle">
      <svg viewBox="0 0 24 24" aria-hidden="true">
        <path d="M6 9a6 6 0 0 1 12 0c0 6 2.5 6 2.5 8H3.5C3.5 15 6 15 6 9ZM10 20a2.5 2.5 0 0 0 4 0"/>
      </svg>
      <span v-if="notifications.unreadCount" class="unread-count">
        {{ notifications.unreadCount > 99 ? '99+' : notifications.unreadCount }}
      </span>
    </button>

    <section v-if="open" class="panel" aria-label="消息通知">
      <div class="actions">
        <strong>消息通知</strong>
        <button :disabled="!notifications.unreadCount || notifications.loading"
          @click="notifications.load(true)">全部已读</button>
      </div>
      <p v-if="notifications.error" class="hint" role="alert">
        {{ notifications.error }} <button @click="notifications.load()">重试</button>
      </p>
      <p v-else-if="!notifications.items.length" class="hint">
        {{ notifications.loading ? '正在加载…' : '暂无通知' }}
      </p>
      <ul v-else>
        <li v-for="item in notifications.items" :key="item.id" :class="{ unread: !item.isRead }">
          <strong>{{ item.title }}</strong>
          <p>{{ item.content }}</p>
          <time :datetime="item.createdAt">{{ timeText(item.createdAt) }}</time>
        </li>
      </ul>
    </section>
  </div>
</template>

<style scoped>
.notifications {
  position: relative;
}

.bell {
  position: relative;
  width: 36px;
  height: 36px;
  border-radius: 50%;
  color: #526078;
  vertical-align: middle;
}

.bell:hover, .bell[aria-expanded="true"] {
  color: #2664ed;
  background: #edf4ff;
}

.bell svg {
  width: 22px;
  height: 22px;
  fill: none;
  stroke: currentColor;
  stroke-width: 1.8;
  stroke-linecap: round;
  stroke-linejoin: round;
}

.unread-count {
  position: absolute;
  top: -3px;
  right: -3px;
  min-width: 19px;
  padding: 0 4px;
  border: 2px solid white;
  border-radius: 12px;
  background: #e74654;
  color: white;
  font-size: 11px;
  line-height: 15px;
}

.panel {
  position: absolute;
  z-index: 10;
  top: calc(100% + 12px);
  right: -10px;
  width: 350px;
  border: 1px solid #e2eaf6;
  border-radius: 16px;
  background: white;
  box-shadow: 0 10px 32px #223b681a;
  font-size: 14px;
  font-weight: 400;
}

.actions {
  padding: 15px 18px;
  border-bottom: 1px solid #edf0f6;
  font-size: 16px;
}

.panel button {
  font-size: 14px;
  color: #2664ed;
}

.hint {
  padding: 32px 16px;
  text-align: center;
  color: #68778f;
}

ul {
  max-height: min(400px, 60vh);
  overflow-y: auto;
  margin: 0;
  padding: 0;
  list-style: none;
}

li {
  padding: 14px 18px 14px 30px;
  overflow-wrap: anywhere;
}

li + li {
  border-top: 1px solid #edf0f6;
}

.unread strong::before {
  content: '';
  display: inline-block;
  width: 7px;
  height: 7px;
  margin: 0 7px 2px -14px;
  border-radius: 50%;
  background: #2664ed;
}

li p {
  margin: 4px 0;
  color: #526078;
}

time {
  font-size: 12px;
  color: #68778f;
}

@media (max-width: 680px) {
  .notifications {
    position: static;
  }

  .panel {
    top: calc(100% + 6px);
    right: 0;
    max-width: 100%;
  }
}
</style>
