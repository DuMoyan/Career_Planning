<script setup lang="ts">
import { onMounted, ref } from 'vue'
import { api } from '../../app/http'
const students = ref<any[]>([]); const detail = ref<any>(null); const error = ref(''); const comment = ref(''); const topic = ref('规划复盘'); const saved = ref('')
onMounted(async () => { students.value = (await api.get('/mentor/students')).data.data.items })
async function select(id: number) { error.value = ''; try { detail.value = (await api.get(`/mentor/students/${id}`)).data.data } catch { error.value = '导师授权已过期、撤销或范围不足' } }
async function submit() { const plan = detail.value.plans[0]; await api.post(`/mentor/plans/${plan.plan_id}/comments`, { student_id: detail.value.student_id, content: comment.value }); saved.value = '批注已提交' }
async function appoint() { await api.post(`/mentor/students/${detail.value.student_id}/appointments`, { scheduled_at: new Date().toISOString(), topic: topic.value }); saved.value = '约谈已记录' }
</script>
<template><section><h3>授权学生</h3><button v-for="student in students" :key="student.student_id" :data-test="`student-${student.student_id}`" @click="select(student.student_id)">{{ student.student_id }} · {{ student.access_scopes.join('、') }}</button><p v-if="error" role="alert">{{ error }}</p><article v-if="detail"><h4>规划进展</h4><p>任务完成 {{ detail.task_summary.done }} / {{ detail.task_summary.total }}</p><div v-for="plan in detail.plans" :key="plan.plan_id">版本 {{ plan.version_no }} · {{ plan.plan_status }}</div><template v-if="detail.plans.length"><textarea v-model="comment" data-test="comment" placeholder="规划批注" /><button data-test="submit-comment" @click="submit">提交批注</button></template><input v-model="topic" data-test="appointment-topic" /><button data-test="submit-appointment" @click="appoint">记录约谈</button><span v-if="saved">{{ saved }}</span></article></section></template>
