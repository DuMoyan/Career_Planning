<script setup lang="ts">
import { onMounted, ref } from 'vue'

import { api } from '../../app/http'

const versions = ref<any[]>([])
onMounted(async () => {
  versions.value = (await api.get('/plans')).data.data.items
})
</script>
<template><section><h2>计划版本历史</h2><p v-if="!versions.length">暂无计划版本</p><article v-for="item in versions" :key="item.plan_id"><strong>版本 {{ item.version_no }}</strong> · {{ item.plan_status }}</article></section></template>
