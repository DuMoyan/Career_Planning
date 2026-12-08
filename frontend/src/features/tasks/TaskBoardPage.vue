<script setup lang="ts">
import { onMounted, ref } from 'vue'
import { api } from '../../app/http'
import CheckinDialog from './CheckinDialog.vue'
const tasks = ref<any[]>([]); const checking = ref<any>(null); const message = ref('')
async function load() { tasks.value = (await api.get('/tasks')).data.data.items }
async function transition(task: any, status: string) { Object.assign(task, (await api.patch(`/tasks/${task.task_id}`, { status })).data.data) }
async function checkin(payload: any) {
  const body = { content: payload.content, actual_hours: payload.actual_hours, proof: payload.proof_url ? { url: payload.proof_url } : null }
  await api.post(`/tasks/${checking.value.task_id}/checkins`, body, { headers: { 'Idempotency-Key': crypto.randomUUID() } })
  checking.value = null; message.value = '打卡成功'
}
onMounted(load)
</script>
<template><section><h2>本周成长任务</h2><p v-if="!tasks.length">当前没有任务，激活规划后会自动生成。</p><p v-if="message">{{ message }}</p><article v-for="task in tasks" :key="task.task_id"><h3>{{ task.task_title }}</h3><p>{{ task.status }} · 截止 {{ task.due_date }} · 预计 {{ task.estimated_hours }} 小时</p><button v-if="task.status === 'TODO'" data-test="start" @click="transition(task, 'DOING')">开始</button><button data-test="open-checkin" @click="checking = task">打卡</button><button v-if="task.status !== 'DONE'" data-test="done" @click="transition(task, 'DONE')">完成</button><button v-if="task.status !== 'DONE'" data-test="delay" @click="transition(task, 'DELAYED')">延期</button></article><CheckinDialog v-if="checking" @submit="checkin" @close="checking = null" /></section></template>
<style scoped>article { margin: 1rem 0; padding: 1rem; background: white; } button { margin-right: .5rem; }</style>
