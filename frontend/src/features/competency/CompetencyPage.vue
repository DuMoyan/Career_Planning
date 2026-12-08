<script setup lang="ts">
import { ref } from 'vue'

import { api } from '../../app/http'

interface Candidate { item_id: string; competency_code: string; description: string; demonstrated_level: number }
interface Evidence { item_id: string; competency_code: string; demonstrated_level: number; description: string }
const error = ref('')
const resumeId = ref('')
const candidates = ref<Candidate[]>([])
const evidence = ref<Evidence[]>([])
const profile = ref<any>(null)

async function upload(event: Event) {
  error.value = ''
  const file = (event.target as HTMLInputElement).files?.[0]
  if (!file) return
  if (!/\.(pdf|docx|txt)$/i.test(file.name)) { error.value = '仅支持 PDF、DOCX 或 TXT 文件'; return }
  if (file.size > 10_485_760) { error.value = '文件不能超过 10MB'; return }
  const body = new FormData(); body.append('file', file)
  const response = await api.post('/resumes', body)
  resumeId.value = response.data.data.document_id
  candidates.value = response.data.data.parsed_items.map((item: any) => ({ ...item, demonstrated_level: 3 }))
}
async function confirm(candidate: Candidate) {
  const items = candidates.value.map((item: any) => ({ ...item, confirmed: item === candidate }))
  await api.put(`/resumes/${resumeId.value}/items`, { items })
  await api.post(`/resumes/${resumeId.value}/confirm`)
  evidence.value.push(candidate as Evidence)
  candidates.value = candidates.value.filter((item) => item !== candidate)
}
async function updateProfile() { profile.value = (await api.post('/competency/profiles/recompute', { reason: 'RESUME_CONFIRMED' })).data.data }
</script>

<template>
  <section><h2>能力画像与证据</h2><p>上传简历后先检查解析草稿，只有明确确认的条目才会成为能力证据。</p>
    <input type="file" accept=".pdf,.docx,.txt" @change="upload" /><p v-if="error" role="alert">{{ error }}</p>
    <article v-for="candidate in candidates" :key="candidate.competency_code" class="candidate"><strong>{{ candidate.competency_code }}</strong><textarea v-model="candidate.description" data-test="candidate-description" /><label>等级<input v-model.number="candidate.demonstrated_level" type="number" min="1" max="4" /></label><button data-test="confirm-evidence" @click="confirm(candidate)">确认创建证据</button></article>
    <h3>已确认证据</h3><ul><li v-for="item in evidence" :key="item.item_id">{{ item.competency_code }} · {{ item.description }} · 证据 {{ item.item_id }}</li></ul>
    <button data-test="update-profile" @click="updateProfile">更新能力画像</button>
    <section v-if="profile"><h3>画像版本 {{ profile.version_no }}</h3><p v-for="(dimension, name) in profile.dimension_scores" :key="name">{{ name }}：{{ dimension.score ?? '证据不足' }}</p></section>
  </section>
</template>
<style scoped>.candidate { display: grid; gap: .5rem; margin: 1rem 0; padding: 1rem; background: white; } textarea { min-height: 70px; }</style>
