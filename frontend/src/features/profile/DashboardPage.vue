<script setup lang="ts">
import { computed, onMounted, ref } from 'vue'

import { api } from '../../app/http'
import ProgressRing from '../../components/ProgressRing.vue'

const goals = ref<any[]>([])
const tasks = ref<any[]>([])
const reports = ref<any[]>([])
const outcomes = ref<any[]>([])
const loading = ref(true)

const done = computed(() => tasks.value.filter((item) => item.status === 'DONE').length)
const doing = computed(() => tasks.value.filter((item) => item.status === 'DOING').length)
const pending = computed(() => tasks.value.length - done.value - doing.value)
const completionRate = computed(() => tasks.value.length ? Math.round(done.value * 100 / tasks.value.length) : 0)
const statusBars = computed(() => [
  { label: '已完成', value: done.value, color: '#2563eb' },
  { label: '进行中', value: doing.value, color: '#f59e0b' },
  { label: '待开始', value: pending.value, color: '#94a3b8' },
])

onMounted(async () => {
  const [goalResult, taskResult, reportResult, outcomeResult] = await Promise.all([
    api.get('/goals'), api.get('/tasks'), api.get('/weekly-reports'), api.get('/outcomes'),
  ])
  goals.value = goalResult.data.data.items
  tasks.value = taskResult.data.data.items
  reports.value = reportResult.data.data.items
  outcomes.value = outcomeResult.data.data.items
  loading.value = false
})
</script>

<template>
  <section>
    <div class="page-heading"><div><span class="eyebrow">CAREER DASHBOARD</span><h2>成长概览</h2><p>用数据查看目标、执行与结果的推进情况。</p></div></div>
    <p v-if="loading">正在加载成长数据…</p>
    <template v-else>
      <div class="metric-grid">
        <article data-test="metric-goals"><span>职业目标</span><strong>{{ goals.length }}</strong><small>持续聚焦方向</small></article>
        <article><span>成长任务</span><strong>{{ tasks.length }}</strong><small>形成行动闭环</small></article>
        <article><span>成长周报</span><strong>{{ reports.length }}</strong><small>记录每周复盘</small></article>
        <article data-test="metric-outcomes"><span>去向记录</span><strong>{{ outcomes.length }}</strong><small>跟踪求职升学</small></article>
      </div>
      <div class="chart-grid">
        <article class="completion-card">
          <div><span class="eyebrow">任务执行</span><h3>本期任务完成度</h3><p data-test="task-summary">已完成 {{ done }} / {{ tasks.length }} 项任务</p></div>
          <ProgressRing data-test="completion-ring" :value="completionRate" label="任务完成率" />
        </article>
        <article class="status-card">
          <span class="eyebrow">状态分布</span><h3>任务推进结构</h3>
          <div v-for="item in statusBars" :key="item.label" class="bar-row">
            <div><span>{{ item.label }}</span><strong>{{ item.value }}</strong></div>
            <div class="bar-track"><i :style="{ width: `${tasks.length ? item.value * 100 / tasks.length : 0}%`, background: item.color }" /></div>
          </div>
        </article>
      </div>
    </template>
  </section>
</template>

<style scoped>
.page-heading { display: flex; justify-content: space-between; margin-bottom: 1.25rem; }
.page-heading h2 { margin: .25rem 0; font-size: 1.8rem; }
.page-heading p, article p { color: #64748b; }
.eyebrow { color: #2563eb; font-size: .72rem; font-weight: 800; letter-spacing: .13em; }
.metric-grid { display: grid; grid-template-columns: repeat(4, 1fr); gap: 1rem; }
.metric-grid article { display: grid; gap: .25rem; padding: 1.25rem; background: white; }
.metric-grid article > span, .metric-grid small { color: #64748b; }
.metric-grid strong { color: #172554; font-size: 2rem; }
.chart-grid { display: grid; grid-template-columns: 1.15fr .85fr; gap: 1rem; margin-top: 1rem; }
.completion-card, .status-card { padding: 1.5rem; background: white; }
.completion-card { display: flex; align-items: center; justify-content: space-between; gap: 1.5rem; }
h3 { margin: .35rem 0 .65rem; }
.bar-row { margin-top: 1rem; }
.bar-row > div:first-child { display: flex; justify-content: space-between; margin-bottom: .4rem; }
.bar-track { height: 12px; overflow: hidden; border-radius: 999px; background: #e2e8f0; }
.bar-track i { display: block; min-width: 2px; height: 100%; border-radius: inherit; }
@media (max-width: 900px) { .metric-grid { grid-template-columns: repeat(2, 1fr); } .chart-grid { grid-template-columns: 1fr; } }
@media (max-width: 560px) { .metric-grid { grid-template-columns: 1fr; } .completion-card { align-items: flex-start; flex-direction: column; } }
</style>
