<script setup lang="ts">
import { onMounted, reactive, ref } from 'vue'
import { api } from '../../app/http'
const items = ref<any[]>([]); const saved = ref(false)
const form = reactive({ track_type: 'JOB', org_name: '', role_name: '', current_stage: 'APPLIED', deadline: '' })
async function load() { items.value = (await api.get('/outcomes')).data.data.items }
async function create() { await api.post('/outcomes', { ...form, deadline: form.deadline || null }); saved.value = true; await load() }
async function advance(item: any) { Object.assign(item, (await api.patch(`/outcomes/${item.track_id}/stage`, { current_stage: 'INTERVIEW', note: '进入面试阶段' })).data.data) }
onMounted(load)
</script>
<template><section><h2>去向跟踪</h2><form class="tracker" @submit.prevent="create"><select v-model="form.track_type"><option value="JOB">求职</option><option value="PROGRAM">升学</option></select><input v-model="form.org_name" placeholder="单位或院校" required /><input v-model="form.role_name" placeholder="岗位或项目" required /><input v-model="form.deadline" type="date" /><button data-test="create-outcome">新增记录</button><span v-if="saved">已保存</span></form><article v-for="item in items" :key="item.track_id"><h3>{{ item.org_name }} · {{ item.role_name }}</h3><p>当前阶段：{{ item.current_stage }}</p><button v-if="item.current_stage === 'APPLIED'" data-test="advance-outcome" @click="advance(item)">推进到面试</button></article><p v-if="!items.length">暂无去向记录。</p></section></template>
<style scoped>.tracker { display: grid; grid-template-columns: repeat(5, 1fr); gap: .75rem; } article { margin-top: 1rem; padding: 1rem; background: white; }</style>
