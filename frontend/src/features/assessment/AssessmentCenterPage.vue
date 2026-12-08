<script setup lang="ts">
import { onMounted, ref } from 'vue'

import { api } from '../../app/http'
import AsyncState from '../../shared/AsyncState.vue'

interface Scale { scale_dict_id: number; name: string; kind: string; version: string; item_count: number }
const state = ref<'loading' | 'error' | 'empty' | 'ready'>('loading')
const scales = ref<Scale[]>([])
async function load() {
  state.value = 'loading'
  try {
    scales.value = (await api.get('/scales')).data.data
    state.value = scales.value.length ? 'ready' : 'empty'
  } catch { state.value = 'error' }
}
onMounted(load)
</script>

<template>
  <section><h2>职业测评</h2><AsyncState :state="state" @retry="load"><article v-for="scale in scales" :key="scale.scale_dict_id"><h3>{{ scale.name }}</h3><p>{{ scale.item_count }} 题 · 版本 {{ scale.version }}</p><RouterLink :to="`/assessments/${scale.scale_dict_id}`">开始或继续</RouterLink></article></AsyncState></section>
</template>
