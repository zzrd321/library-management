<script setup lang="ts">
import { computed, onBeforeUnmount, onMounted, ref, watch } from 'vue'
import * as echarts from 'echarts/core'
import type { EChartsCoreOption } from 'echarts/core'
import { Loading } from '@element-plus/icons-vue'

import EmptyState from '@/components/EmptyState.vue'

/**
 * 图表容器（T32 支援）：只负责挂载 ECharts、自适应尺寸、三态（加载/空/正常）。
 * 具体图由 utils/charts.ts 的 build*Option 生成，页面不要直接操作 echarts.init。
 */
const props = withDefaults(
  defineProps<{
    option: EChartsCoreOption
    height?: number | string
    loading?: boolean
    empty?: boolean
    emptyText?: string
  }>(),
  {
    height: 300,
    loading: false,
    empty: false,
    emptyText: '暂无数据',
  },
)

const elRef = ref<HTMLDivElement | null>(null)
let chart: ReturnType<typeof echarts.init> | null = null
let observer: ResizeObserver | null = null

const heightStyle = computed(() =>
  typeof props.height === 'number' ? `${props.height}px` : props.height,
)

function render(): void {
  if (!chart) return
  // notMerge=true：切换筛选条件时不要保留上一份 series，避免图例错位
  chart.setOption(props.option, true)
}

onMounted(() => {
  if (!elRef.value) return
  chart = echarts.init(elRef.value, undefined, { renderer: 'canvas' })
  render()

  // 侧边栏折叠、窗口缩放、抽屉打开都会改变容器宽度
  observer = new ResizeObserver(() => chart?.resize())
  observer.observe(elRef.value)
})

onBeforeUnmount(() => {
  observer?.disconnect()
  observer = null
  chart?.dispose()
  chart = null
})

watch(() => props.option, render, { deep: true })

// 空态切到正常态后容器才可见，需要补一次 resize
watch(
  () => props.empty,
  (isEmpty) => {
    if (!isEmpty) requestAnimationFrame(() => chart?.resize())
  },
)
</script>

<template>
  <div class="chart-card" :style="{ height: heightStyle }">
    <div ref="elRef" v-show="!empty" class="chart-card__canvas" />

    <div v-if="loading" class="chart-card__mask">
      <el-icon class="is-loading" :size="20"><Loading /></el-icon>
      <span>加载中…</span>
    </div>
    <div v-else-if="empty" class="chart-card__empty">
      <EmptyState :description="emptyText" :image-size="64" />
    </div>
  </div>
</template>

<style scoped>
.chart-card {
  position: relative;
  width: 100%;
}

.chart-card__canvas {
  width: 100%;
  height: 100%;
}

.chart-card__mask {
  position: absolute;
  inset: 0;
  display: flex;
  gap: 8px;
  align-items: center;
  justify-content: center;
  color: var(--app-text-secondary);
  background: rgb(255 255 255 / 70%);
}

.chart-card__empty {
  display: flex;
  align-items: center;
  justify-content: center;
  height: 100%;
}
</style>
