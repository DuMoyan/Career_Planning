<script setup lang="ts">
import { computed, onMounted, ref } from 'vue'
import { api } from '../../app/http'

const data = ref<any>({})
const exported = ref<any[]>([])
const definitions = [
  { key: 'students', label: '学生', color: '#2563eb' },
  { key: 'active_goals', label: '有效目标', color: '#7c3aed' },
  { key: 'active_plans', label: '激活计划', color: '#0891b2' },
  { key: 'open_tasks', label: '待办任务', color: '#f59e0b' },
  { key: 'outcomes', label: '去向记录', color: '#16a34a' },
]
const metrics = computed(() => {
  const max = Math.max(1, ...definitions.map((item) => Number(data.value[item.key]) || 0))
  return definitions.map((item) => ({
    ...item,
    value: Number(data.value[item.key]) || 0,
    percentage: Math.round((Number(data.value[item.key]) || 0) * 100 / max),
  }))
})

onMounted(async () => { data.value = (await api.get('/admin/dashboard')).data.data })
async function exportStudents() { exported.value = (await api.get('/admin/export/students')).data.data.items }
</script>

<template>
  <section>
    <div class="heading"><div><span>OPERATIONS CENTER</span><h2>管理数据中心</h2><p>核心运营数据均来自当前业务库。</p></div><button data-test="export-students" @click="exportStudents">查看脱敏导出</button></div>
    <div class="cards">
      <article v-for="item in metrics" :key="item.key"><span>{{ item.label }}</span><strong>{{ item.value }}</strong><small>当前累计</small></article>
    </div>
    <article class="chart-card">
      <div class="chart-title"><div><span>业务规模</span><h3>核心指标对比</h3></div><small>按当前最大指标归一化展示</small></div>
      <div v-for="item in metrics" :key="item.key" class="bar-row" data-test="admin-bar">
        <span>{{ item.label }}</span>
        <div class="track"><i :style="{ '--value': item.percentage, width: `${item.percentage}%`, background: item.color }" :data-test="`bar-${item.key}`" /></div>
        <strong>{{ item.value }}</strong>
      </div>
    </article>
    <article v-if="exported.length" class="export-card"><h3>脱敏学生数据</h3><p v-for="item in exported" :key="item.student_id">{{ item.student_no }} · {{ item.real_name }} · {{ item.major_code }}</p></article>
  </section>
</template>

<style scoped>
.heading { display: flex; align-items: end; justify-content: space-between; gap: 1rem; margin-bottom: 1rem; }
.heading span, .chart-title span { color: #2563eb; font-size: .72rem; font-weight: 800; letter-spacing: .13em; }
.heading h2, .chart-title h3 { margin: .25rem 0; }
.heading p, small { color: #64748b; }
.cards { display: grid; grid-template-columns: repeat(5, 1fr); gap: 1rem; }
.cards article { display: grid; gap: .25rem; padding: 1.25rem; background: white; }
.cards article > span { color: #64748b; }
.cards strong { color: #172554; font-size: 2rem; }
.chart-card, .export-card { margin-top: 1rem; padding: 1.5rem; background: white; }
.chart-title { display: flex; align-items: end; justify-content: space-between; margin-bottom: 1rem; }
.bar-row { display: grid; grid-template-columns: 90px 1fr 42px; align-items: center; gap: .85rem; margin-top: .9rem; }
.track { height: 16px; overflow: hidden; border-radius: 999px; background: #e2e8f0; }
.track i { display: block; min-width: 3px; height: 100%; border-radius: inherit; transition: width .35s ease; }
@media (max-width: 960px) { .cards { grid-template-columns: repeat(2, 1fr); } }
@media (max-width: 620px) { .heading, .chart-title { align-items: flex-start; flex-direction: column; } .cards { grid-template-columns: 1fr; }.bar-row { grid-template-columns: 74px 1fr 36px; } }
</style>
