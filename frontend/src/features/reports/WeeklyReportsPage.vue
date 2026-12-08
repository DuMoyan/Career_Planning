<script setup lang="ts">
import { onMounted, ref } from 'vue'
import { api } from '../../app/http'
import { weekStartInTimeZone } from './weekStart'
const report = ref<any>(null); const reports = ref<any[]>([])
async function load() { reports.value = (await api.get('/weekly-reports')).data.data.items }
async function generate() { report.value = (await api.post('/weekly-reports', { week_start: weekStartInTimeZone() })).data.data; await load() }
onMounted(load)
</script>
<template><section><h2>成长周报</h2><button data-test="generate-report" @click="generate">生成本周复盘</button><article v-if="report"><h3>{{ report.week_start }}</h3><div class="metrics"><strong>{{ report.completion_rate }}%</strong><span>完成 {{ report.completed_count }} / {{ report.task_count }}</span><span>{{ report.actual_hours }} / {{ report.estimated_hours }} 小时</span></div><p>{{ report.advice }}</p><small>规则建议 · {{ report.action }}</small></article><h3 v-if="reports.length">历史周报</h3><p v-for="item in reports" :key="item.report_id">{{ item.week_start }} · 完成率 {{ item.completion_rate }}%</p></section></template>
<style scoped>.metrics { display: flex; gap: 1.5rem; padding: 1rem; background: #eff6ff; }.metrics strong { color: #1e3a8a; font-size: 2rem; }</style>
