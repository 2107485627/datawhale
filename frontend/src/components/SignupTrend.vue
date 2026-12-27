<script setup lang="ts">
import { computed } from 'vue'
import type { Stats } from '@/api/types'

const props = defineProps<{ activity: Stats }>()

const summary = computed(() => {
  let total = 0
  let peak = 1 // 七天都是 0 时，柱高仍然可以正常计算
  for (const day of props.activity.dailyTrend) {
    total += day.count
    peak = Math.max(peak, day.count)
  }
  return { total, peak }
})
</script>

<template>
  <article class="trend" aria-label="每日报名趋势">
    <div class="actions">
      <h2>每日报名趋势</h2>
      <p class="info">近 7 天提交 <b>{{ summary.total }}</b> 次</p>
    </div>
    <p class="caption">
      <span>{{ activity.title }} · 北京时间</span>
      <span>含已撤回和已拒绝的报名，改报另计一次</span>
    </p>
    <p v-if="!summary.total" class="no-signups">近 7 天暂无报名</p>
    <div class="chart">
      <div v-for="day in activity.dailyTrend" :key="day.date" class="day"
        :title="day.date + ' 提交 ' + day.count + ' 次'">
        <strong>{{ day.count }}</strong>
        <div class="bar" :style="{ height: day.count / summary.peak * 100 + 'px' }"></div>
        <time :datetime="day.date">{{ day.date.slice(5).replace('-', '/') }}</time>
      </div>
    </div>
  </article>
</template>

<style scoped>
.trend {
  padding: 20px 24px;
  margin-bottom: 24px;
}

h2 {
  margin: 0;
  font-size: 21px;
}

b {
  color: #2463e9;
  font-size: 19px;
}

.caption {
  display: flex;
  flex-wrap: wrap;
  justify-content: space-between;
  column-gap: 12px;
  margin-top: 4px;
  color: #68778f;
  font-size: 14px;
  overflow-wrap: anywhere;
}

.no-signups {
  text-align: center;
  line-height: 100px;
  color: #68778f;
}

.chart {
  display: grid;
  grid-template-columns: repeat(7, minmax(0, 1fr));
  margin-top: 18px;
}

.day {
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: flex-end;
}

.bar {
  width: min(50%, 48px);
  margin-top: 5px;
  border-radius: 6px 6px 0 0;
  background: #3879ed;
}

time {
  width: 100%;
  border-top: 1px solid #d4def1;
  padding-top: 8px;
  color: #526078;
  text-align: center;
  font-size: 13px;
}

@media (max-width: 680px) {
  .trend {
    padding: 16px 12px;
    margin-bottom: 18px;
  }

  h2, b {
    font-size: 17px;
  }

  time, .caption {
    font-size: 12px;
  }
}
</style>
