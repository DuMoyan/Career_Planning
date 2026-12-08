<script setup lang="ts">
import { computed, onMounted, ref } from 'vue'

import { api } from '../../app/http'
import TargetComparePage from './TargetComparePage.vue'

interface Target { target_id: number; target_name: string; category: string; source_name: string; verified_at: string; status: string }
const keyword = ref('')
const targets = ref<Target[]>([])
const selected = ref<string[]>([])
const comparison = ref<any[]>([])
const goal = ref<{ target_id: string | number; deadline: string; weekly_hours: number; constraints: string }>({ target_id: '', deadline: '', weekly_hours: 5, constraints: '' })
const goalSaved = ref(false)
const canCompare = computed(() => selected.value.length >= 2 && selected.value.length <= 3)
async function load() { targets.value = (await api.get('/targets', { params: { keyword: keyword.value || undefined } })).data.data.items }
function toggle(id: string, checked: boolean) {
  if (checked && selected.value.length < 3) selected.value.push(id)
  if (!checked) selected.value = selected.value.filter((item) => item !== id)
}
async function compare() {
  const params = new URLSearchParams()
  selected.value.forEach((id) => params.append('target_ids', id))
  comparison.value = (await api.get(`/targets/compare?${params.toString()}`)).data.data
  if (!goal.value.target_id) goal.value.target_id = comparison.value[0]?.target_id || ''
}
async function createGoal() {
  await api.post('/goals', {
    target_id: goal.value.target_id,
    target_date: goal.value.deadline,
    weekly_hours: Number(goal.value.weekly_hours),
    constraints: goal.value.constraints.trim() ? { note: goal.value.constraints.trim() } : null,
    is_primary: true,
  })
  goalSaved.value = true
}
onMounted(load)
</script>

<template><section><h2>职业目标探索</h2><form @submit.prevent="load"><input v-model="keyword" placeholder="搜索岗位或院校" /><button>搜索</button></form><p>请选择 2–3 个目标进行比较。</p><div class="cards"><label v-for="target in targets" :key="target.target_id"><input :data-test="`select-${target.target_id}`" type="checkbox" :checked="selected.includes(String(target.target_id))" :disabled="!selected.includes(String(target.target_id)) && selected.length >= 3" @change="toggle(String(target.target_id), ($event.target as HTMLInputElement).checked)" /><strong>{{ target.target_name }}</strong><span>{{ target.category }} · 来源 {{ target.source_name }} · 核验 {{ target.verified_at }}</span></label></div><button data-test="compare" :disabled="!canCompare" @click="compare">比较所选目标</button><TargetComparePage v-if="comparison.length" :targets="comparison" /><form v-if="comparison.length" class="goal-form" @submit.prevent="createGoal"><h3>建立主目标</h3><label>目标<select v-model="goal.target_id" data-test="goal-target" required><option v-for="target in comparison" :key="target.target_id" :value="target.target_id">{{ target.target_name }}</option></select></label><label>截止日期<input v-model="goal.deadline" data-test="goal-deadline" type="date" required /></label><label>每周投入（小时）<input v-model.number="goal.weekly_hours" data-test="goal-hours" type="number" min="1" max="168" required /></label><label>现实约束<textarea v-model="goal.constraints" placeholder="城市、课程或时间限制" /></label><button data-test="goal-submit">保存为主目标</button><p v-if="goalSaved">主目标已保存</p></form></section></template>
<style scoped>.cards { display: grid; gap: .75rem; margin: 1rem 0; }.cards label { display: flex; gap: 1rem; padding: 1rem; background: white; }.cards span { color: #64748b; }.goal-form { display: grid; gap: .75rem; margin-top: 1rem; padding: 1rem; background: white; }.goal-form label { display: grid; gap: .35rem; }</style>
