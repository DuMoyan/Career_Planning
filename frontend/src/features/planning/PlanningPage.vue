<script setup lang="ts">
import { onMounted, ref } from 'vue'
import { api } from '../../app/http'
const goals = ref<any[]>([]); const run = ref<any>(null); const error = ref(''); const confirming = ref(false); const activated = ref(false)
async function loadGoals() { goals.value = (await api.get('/goals')).data.data.items }
async function generate() {
  const primary = goals.value.find((item) => item.is_primary)
  if (!primary) { error.value = '请先设置主目标'; return }
  error.value = ''
  run.value = (await api.post('/agent-runs', { goal_id: primary.goal_id })).data.data
}
function prepareActivation() { confirming.value = true }
async function activate() {
  await api.post(`/plans/${run.value.plan_id}/activate`, {}, { headers: { 'Idempotency-Key': crypto.randomUUID() } })
  confirming.value = false; activated.value = true
}
onMounted(loadGoals)
</script>
<template><section><h2>智能规划</h2><p>系统基于主目标和每周投入生成可执行规划；激活后自动创建成长任务。</p><button data-test="generate" @click="generate">生成规划草稿</button><p v-if="error" role="alert">{{ error }}</p><p v-if="run">{{ run.run_status === 'COMPLETED' ? '规划草稿已生成' : run.run_status }}</p><article v-if="run?.plan" class="plan"><strong class="badge">规则生成 · 稳定可复现</strong><h3>{{ run.plan.plan_content.title }}</h3><p>{{ run.plan.plan_content.summary }}</p><h3>里程碑</h3><div v-for="milestone in run.plan.milestones" :key="milestone.no"><strong>{{ milestone.title }}</strong><small>计划日期：{{ milestone.due_date }}</small></div><button data-test="prepare-activate" @click="prepareActivation">准备激活</button></article><div v-if="confirming" role="dialog"><p>激活后将创建成长任务，确认激活？</p><button data-test="confirm-activate" @click="activate">确认激活</button></div><p v-if="activated">计划已激活，可前往任务看板执行。</p></section></template>
<style scoped>.plan { display: grid; gap: .75rem; margin-top: 1rem; padding: 1.5rem; background: white; }.badge { width: fit-content; padding: .3rem .6rem; color: #92400e; background: #fef3c7; border-radius: 999px; } small { display: block; }</style>
