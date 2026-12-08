<script setup lang="ts">
import { onMounted, ref } from 'vue'

import { api } from '../../app/http'

const props = defineProps<{ recordId: string }>()
const report = ref<Record<string, any> | null>(null)
onMounted(async () => { report.value = (await api.get(`/assessments/${props.recordId}/report`)).data.data })
</script>

<template>
  <section v-if="report"><h2>测评报告</h2><p>{{ report.data_date }} · 版本 {{ report.scale_version }}</p>
    <div data-test="interest-chart" class="chart"><h3>维度结果</h3><p v-for="(score, name) in report.dimension_scores" :key="name">{{ name }}：{{ score }}</p></div>
    <p class="disclaimer">{{ report.disclaimer }}</p>
  </section>
</template>
<style scoped>.chart { padding: 1rem; border-left: 4px solid #0d9488; background: white; }.disclaimer { color: #64748b; }</style>
