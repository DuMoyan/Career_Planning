<script setup lang="ts">
import { onMounted, ref } from 'vue'
import { api } from '../../app/http'
const data = ref<any>({}); const exported = ref<any[]>([])
onMounted(async () => { data.value = (await api.get('/admin/dashboard')).data.data })
async function exportStudents() { exported.value = (await api.get('/admin/export/students')).data.data.items }
</script>
<template><section><p>核心运营数据均来自当前业务库。</p><div class="cards"><article><strong>{{ data.students || 0 }}</strong><span>学生</span></article><article><strong>{{ data.active_goals || 0 }}</strong><span>有效目标</span></article><article><strong>{{ data.active_plans || 0 }}</strong><span>激活计划</span></article><article><strong>{{ data.open_tasks || 0 }}</strong><span>待办任务</span></article><article><strong>{{ data.outcomes || 0 }}</strong><span>去向记录</span></article></div><button data-test="export-students" @click="exportStudents">查看脱敏导出</button><p v-for="item in exported" :key="item.student_id">{{ item.student_no }} · {{ item.real_name }} · {{ item.major_code }}</p></section></template>
<style scoped>.cards { display: grid; grid-template-columns: repeat(5, 1fr); gap: 1rem; margin: 1rem 0; } article { display: grid; padding: 1rem; background: white; } strong { font-size: 2rem; color: #92400e; }</style>
