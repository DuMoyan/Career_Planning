<script setup lang="ts">
import { onMounted, reactive, ref } from 'vue'

import { api } from '../../app/http'
import AsyncState from '../../shared/AsyncState.vue'

interface StudentProfile {
  student_no: string
  cohort_year: number
  college_code: string | null
  major_code: string | null
  grade_level: string | null
  degree_level: string
  gpa_value: number | null
  gpa_scale: number
  available_hours: number
  constraints: Record<string, unknown>
  experiences: Array<Record<string, unknown>>
  skills: Array<Record<string, unknown>>
  career_preference: Record<string, unknown>
  self_reflection: string | null
  contact_visibility: string
  consent_status: string
  profile_completeness: number
  content_version: number
  updated_at: string
}

const state = ref<'loading' | 'error' | 'ready'>('loading')
const error = ref('')
const saved = ref(false)
const metadata = reactive({ completeness: 0, version: 1, updatedAt: '' })
const form = reactive({
  college_code: '',
  major_code: '',
  grade_level: '',
  degree_level: 'BACHELOR',
  gpa_value: null as number | null,
  gpa_scale: 5,
  available_hours: 10,
  constraints: {} as Record<string, unknown>,
  experiences: [] as Array<Record<string, unknown>>,
  skills: [] as Array<Record<string, unknown>>,
  career_preference: {} as Record<string, unknown>,
  self_reflection: '',
  contact_visibility: 'MASKED',
  consent_status: 'PENDING',
})

function applyProfile(profile: StudentProfile) {
  Object.assign(form, profile)
  metadata.completeness = profile.profile_completeness
  metadata.version = profile.content_version
  metadata.updatedAt = profile.updated_at
}

async function load() {
  state.value = 'loading'
  try {
    const response = await api.get('/students/me/profile')
    applyProfile(response.data.data)
    state.value = 'ready'
  } catch {
    state.value = 'error'
  }
}

async function save() {
  saved.value = false
  if (form.available_hours < 0 || form.available_hours > 168) {
    error.value = '每周可用时间必须在 0–168 小时之间'
    return
  }
  error.value = ''
  const response = await api.put('/students/me/profile', { ...form })
  applyProfile(response.data.data)
  saved.value = true
}

onMounted(load)
</script>

<template>
  <section>
    <header class="page-heading">
      <div><h2>个人档案</h2><p>用于生成与你实际情况一致的职业目标与行动计划。</p></div>
      <div class="metadata">档案完整度 {{ metadata.completeness }}% · 版本 {{ metadata.version }}</div>
    </header>
    <AsyncState :state="state" error="档案加载失败或当前账号无权访问" @retry="load">
      <form class="form-grid" @submit.prevent="save">
        <label>学院代码<input v-model="form.college_code" /></label>
        <label>专业代码<input v-model="form.major_code" data-test="major-code" /></label>
        <label>年级<input v-model="form.grade_level" /></label>
        <label>学历层次<select v-model="form.degree_level"><option value="BACHELOR">本科</option><option value="MASTER">硕士</option></select></label>
        <label>GPA<input v-model.number="form.gpa_value" type="number" min="0" :max="form.gpa_scale" step="0.01" /></label>
        <label>GPA 满分<input v-model.number="form.gpa_scale" type="number" min="1" step="0.1" /></label>
        <label>每周可用小时<input v-model.number="form.available_hours" data-test="hours" type="number" min="0" max="168" /></label>
        <label class="wide">自我反思<textarea v-model="form.self_reflection" rows="4" /></label>
        <p v-if="error" role="alert" class="wide">{{ error }}</p>
        <div class="actions wide"><button type="submit">保存档案</button><span v-if="saved" role="status">已保存，版本 {{ metadata.version }}</span></div>
      </form>
    </AsyncState>
  </section>
</template>

<style scoped>
.page-heading { display: flex; justify-content: space-between; gap: 1rem; align-items: end; margin-bottom: 1.25rem; }
.page-heading h2 { margin-bottom: .25rem; } .page-heading p, .metadata { color: #64748b; }
.metadata { padding: .55rem .8rem; background: #ecfdf5; border-radius: 999px; white-space: nowrap; }
.form-grid { display: grid; max-width: 760px; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 1rem; }
label { display: grid; gap: .4rem; color: #334155; } input, select, textarea { padding: .65rem; border: 1px solid #cbd5e1; border-radius: 8px; }
.wide { grid-column: 1 / -1; } .actions { display: flex; align-items: center; gap: 1rem; }
button { padding: .7rem 1.2rem; color: white; background: #0d9488; border: 0; border-radius: 8px; }
</style>
