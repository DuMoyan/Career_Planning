<script setup lang="ts">
import { AxiosError } from 'axios'
import { onMounted, reactive, ref } from 'vue'

import { api } from '../../app/http'

const state = ref<'loading' | 'ready' | 'forbidden' | 'error'>('loading')
const saved = ref(false)
const form = reactive({ consent_status: 'PENDING', contact_visibility: 'MASKED' })

async function load() {
  state.value = 'loading'
  try {
    const response = await api.get('/students/me/profile')
    form.consent_status = response.data.data.consent_status
    form.contact_visibility = response.data.data.contact_visibility
    state.value = 'ready'
  } catch (error) {
    state.value = error instanceof AxiosError && error.response?.status === 403 ? 'forbidden' : 'error'
  }
}

async function save() {
  saved.value = false
  const response = await api.put('/students/me/profile', { ...form })
  Object.assign(form, response.data.data)
  saved.value = true
}

onMounted(load)
</script>

<template>
  <section>
    <h2>隐私与数据授权</h2>
    <p class="lead">系统仅在最小必要范围内使用档案数据；导师访问还必须同时满足有效关系、数据范围和授权期限。</p>
    <p v-if="state === 'loading'">正在加载隐私设置…</p>
    <p v-else-if="state === 'forbidden'" role="alert">当前账号无权访问学生隐私设置。</p>
    <p v-else-if="state === 'error'" role="alert">隐私设置加载失败，请稍后重试。</p>
    <form v-else @submit.prevent="save">
      <label>数据使用授权
        <select v-model="form.consent_status" data-test="consent-status">
          <option value="GRANTED">已授权</option><option value="PENDING">待确认</option><option value="REVOKED">已撤回</option>
        </select>
        <small>撤回后不会新增基于档案的共享或分析，但依法留存的审计记录不受影响。</small>
      </label>
      <label>联系方式可见性
        <select v-model="form.contact_visibility" data-test="contact-visibility">
          <option value="MASKED">脱敏显示</option><option value="PRIVATE">仅本人可见</option><option value="AUTHORIZED">授权导师可见</option>
        </select>
        <small>建议保持“脱敏显示”，仅在确有协同需要时扩大范围。</small>
      </label>
      <div><button type="submit">保存隐私设置</button><span v-if="saved" role="status">隐私设置已保存</span></div>
    </form>
  </section>
</template>

<style scoped>
.lead { max-width: 760px; color: #64748b; line-height: 1.7; }
form { display: grid; max-width: 680px; gap: 1.2rem; margin-top: 1.5rem; }
label { display: grid; gap: .5rem; } select { padding: .65rem; border: 1px solid #cbd5e1; border-radius: 8px; }
small { color: #64748b; line-height: 1.5; } button { padding: .7rem 1.1rem; color: white; background: #0d9488; border: 0; border-radius: 8px; margin-right: 1rem; }
</style>
