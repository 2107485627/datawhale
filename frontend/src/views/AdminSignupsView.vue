<script setup lang="ts">
import { computed, onMounted, ref } from 'vue'
import SignupTrend from '@/components/SignupTrend.vue'
import { exportSignups, getAdminSignups, getStats, reviewSignup } from '@/api/admin'
import { errorText } from '@/api/request'
import type { AdminSignup, Stats } from '@/api/types'
import { activityStatus, courseImage, roleName, signupStatus, timeText } from '@/utils/format'

const stats = ref<Stats[]>([])
const trendId = ref<number>()
const trendActivity = computed(() =>
  stats.value.find(item => item.activityId === trendId.value) ?? stats.value[0]
)
const rows = ref<AdminSignup[]>([])
const activity = ref('')
const status = ref('pending')
const page = ref(1)
const pageSize = 5
const total = ref(0)
const pages = computed(() => Math.ceil(total.value / pageSize))
const selected = ref<AdminSignup>()
const dialog = ref<HTMLDialogElement>()
const loading = ref(false)
const saving = ref(false)
const error = ref('')

async function load(targetPage: number) {
  loading.value = true
  error.value = ''
  try {
    stats.value = await getStats()
    const data = await getAdminSignups({
      page: targetPage,
      pageSize,
      activityId: activity.value || undefined,
      status: status.value || undefined,
    })
    page.value = targetPage
    rows.value = data.items
    total.value = data.total
  } catch (reason) {
    error.value = errorText(reason)
  } finally {
    loading.value = false
  }
}

function showDetails(item: AdminSignup) {
  selected.value = item
  dialog.value?.showModal()
}

async function review(action: 'approve' | 'reject') {
  if (!selected.value || saving.value) return
  saving.value = true
  try {
    await reviewSignup(selected.value.id, action)
  } catch (reason) {
    alert(errorText(reason))
  } finally {
    saving.value = false
    dialog.value?.close()
  }
  await load(page.value)
  if (!error.value && !rows.value.length && page.value > 1) await load(page.value - 1)
}

onMounted(() => load(1))
</script>

<template>
  <main class="container">
    <h1 class="my-title">活动统计 <span class="info">点击活动查看每日报名趋势</span></h1>
    <div class="overview">
      <button v-for="stat in stats" :key="stat.activityId" type="button" class="stat-card"
        :aria-pressed="trendActivity?.activityId === stat.activityId" @click="trendId = stat.activityId">
        <span class="course">
          <img :src="courseImage(stat.activityId)" alt="">
          <span>
            <span class="stat-title">{{ stat.title }}</span>
            <span class="info">{{ activityStatus[stat.status] }}</span>
          </span>
        </span>
        <span class="numbers">
          <span><strong>{{ stat.active }}</strong>有效报名</span>
          <span><strong class="waiting">{{ stat.pending }}</strong>待审核</span>
          <span><strong class="passed">{{ stat.approved }}</strong>已通过</span>
        </span>
      </button>
    </div>

    <SignupTrend v-if="trendActivity" :activity="trendActivity" />

    <article class="list">
      <div class="actions filters">
        <h2>报名列表 <span class="count">{{ total }}</span></h2>
        <div>
          <select v-model="activity" aria-label="按活动筛选" :disabled="loading" @change="load(1)">
            <option value="">全部活动</option>
            <option v-for="course in stats" :key="course.activityId" :value="String(course.activityId)">
              {{ course.title }}
            </option>
          </select>
          <select v-model="status" aria-label="按状态筛选" :disabled="loading" @change="load(1)">
            <option value="">全部状态</option>
            <option v-for="(label, key) in signupStatus" :key="key" :value="key">{{ label }}</option>
          </select>
        </div>
        <button type="button" class="primary export" :disabled="loading || !!error"
          title="导出当前筛选条件下的全部报名记录（CSV）" @click="exportSignups(activity, status)">
          <svg viewBox="0 0 24 24" aria-hidden="true">
            <path d="M12 3v12m-5-5 5 5 5-5M4 15v5h16v-5" />
          </svg>
          导出名单
        </button>
      </div>

      <p v-if="error" class="notice" role="alert">{{ error }} <button @click="load(page)">重试</button></p>
      <p v-else-if="loading" class="no-results">正在加载报名记录…</p>
      <table v-else aria-label="助教报名列表">
        <thead>
          <tr>
            <th>报名人</th>
            <th>活动名称</th>
            <th>报名岗位</th>
            <th>报名时间</th>
            <th>状态</th>
            <th>操作</th>
          </tr>
        </thead>
        <tbody>
          <tr v-for="item in rows" :key="item.id">
            <td class="person">{{ item.name }} <small>{{ item.username }}</small></td>
            <td>{{ item.title }}</td>
            <td class="job">{{ roleName(item.roleType) }}</td>
            <td class="time">{{ timeText(item.appliedAt) }}</td>
            <td class="state">
              <span class="badge" :data-status="signupStatus[item.status]">{{ signupStatus[item.status] }}</span>
            </td>
            <td class="operation">
              <button @click="showDetails(item)">{{ item.status === 'pending' && !item.ended ? '审核' : '查看详情' }}</button>
            </td>
          </tr>
        </tbody>
      </table>

      <p v-if="!loading && !error && !rows.length" class="no-results">暂无符合条件的报名记录</p>
      <div v-if="!loading && !error && pages > 1" class="pager">
        <button class="secondary" :disabled="page === 1" @click="load(page - 1)">上一页</button>
        <span>{{ page }} / {{ pages }}</span>
        <button class="secondary" :disabled="page === pages" @click="load(page + 1)">下一页</button>
      </div>
    </article>
  </main>

  <dialog ref="dialog" aria-labelledby="detail-title">
    <div v-if="selected" class="details">
      <div class="actions">
        <h2 id="detail-title">报名详情</h2>
        <button class="close" aria-label="关闭" @click="dialog?.close()">×</button>
      </div>
      <div class="summary">
        <h3>{{ selected.title }}</h3>
        <span class="badge" :data-status="signupStatus[selected.status]">{{ signupStatus[selected.status] }}</span>
        <p>{{ roleName(selected.roleType) }} · 剩余 {{ selected.remaining }} 个名额</p>
      </div>
      <dl>
        <dt>姓名</dt><dd>{{ selected.name }}</dd>
        <dt>微信号</dt><dd>{{ selected.wechat }}</dd>
        <dt>当前身份</dt><dd>{{ selected.identity === 'student' ? '学生' : '在职' }}</dd>
        <dt>学校</dt><dd>{{ selected.school }}</dd>
        <dt>报名时间</dt><dd>{{ timeText(selected.appliedAt) }}</dd>
      </dl>
      <template v-if="selected.status === 'pending' && !selected.ended">
        <p v-if="selected.remaining === 0" class="warning">该岗位名额已满，暂时无法通过。</p>
        <div class="form-buttons">
          <button class="secondary reject" :disabled="saving" @click="review('reject')">拒绝</button>
          <button class="primary" :disabled="saving || selected.remaining === 0" @click="review('approve')">通过</button>
        </div>
      </template>
    </div>
  </dialog>
</template>

<style scoped src="../styles/admin.css"></style>
