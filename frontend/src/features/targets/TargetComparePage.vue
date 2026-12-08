<script setup lang="ts">
defineProps<{ targets: any[] }>()
const label: Record<string, string> = { SATISFIED: '已满足', DEVELOPABLE_GAP: '可发展差距', HARD_UNMET: '硬性要求未满足', UNKNOWN: '证据不足，待核验' }
</script>
<template><section class="comparison"><article v-for="target in targets" :key="target.target_id"><h3>{{ target.target_name }}</h3><section data-test="preference-section"><h4>目标要求逐项对照</h4><p>对照仅提供证据状态，不给出唯一职业结论。</p></section><section data-test="ability-section"><h4>能力差距</h4><p v-for="gap in target.requirements" :key="gap.code">{{ gap.code }}：{{ label[gap.status] }} · 来源 {{ gap.source }}</p></section></article></section></template>
<style scoped>.comparison { display: grid; grid-template-columns: repeat(auto-fit, minmax(280px, 1fr)); gap: 1rem; } article { padding: 1rem; background: white; } [data-test="ability-section"] { border-top: 1px solid #cbd5e1; }</style>
