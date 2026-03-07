<template>
  <!-- 概览页面：显示上下文使用情况和统计信息 -->
  <div class="overview">
    <!-- 上下文使用量进度条 -->
    <div class="card">
      <div class="card-title">上下文使用量</div>
      <div class="progress-bar-wrap">
        <div
          class="progress-bar"
          :style="{ width: percentage + '%', background: progressColor }"
        ></div>
      </div>
      <div class="progress-label">
        {{ totalTokens.toLocaleString() }} / {{ contextSize.toLocaleString() }} tokens
        ({{ percentage }}%)
      </div>
    </div>

    <!-- 统计卡片行 -->
    <div class="stat-row">
      <div class="stat-card">
        <div class="stat-value">{{ totalTokens.toLocaleString() }}</div>
        <div class="stat-label">当前 Token 数</div>
      </div>
      <div class="stat-card">
        <div class="stat-value">{{ percentage }}%</div>
        <div class="stat-label">上下文占用</div>
      </div>
      <div class="stat-card">
        <div class="stat-value">{{ estimatedRounds }}</div>
        <div class="stat-label">预估剩余轮数</div>
      </div>
      <div class="stat-card">
        <div class="stat-value">{{ savedTokens.toLocaleString() }}</div>
        <div class="stat-label">本次已节省 Token</div>
      </div>
    </div>

    <!-- Token 分布饼图 + 节省费用 -->
    <div class="two-col">
      <div class="card">
        <div class="card-title">Token 占用分布</div>
        <v-chart class="chart" :option="pieOption" autoresize />
      </div>
      <div class="card">
        <div class="card-title">本次 Session 统计</div>
        <div class="session-info">
          <div class="info-row">
            <span class="info-label">原始 Token:</span>
            <span class="info-val">{{ originalTokens.toLocaleString() }}</span>
          </div>
          <div class="info-row">
            <span class="info-label">压缩后 Token:</span>
            <span class="info-val">{{ (originalTokens - savedTokens).toLocaleString() }}</span>
          </div>
          <div class="info-row">
            <span class="info-label">节省 Token:</span>
            <span class="info-val highlight">{{ savedTokens.toLocaleString() }}</span>
          </div>
          <div class="info-row">
            <span class="info-label">预估节省费用:</span>
            <span class="info-val highlight">${{ estimatedSaving }}</span>
          </div>
          <div class="divider"></div>
          <div class="card-title" style="font-size:13px;margin-bottom:8px;">已启用策略</div>
          <div v-for="s in strategyList" :key="s.key" class="strategy-item">
            <span :class="['strategy-icon', s.enabled ? 'on' : 'off']">
              {{ s.enabled ? '✅' : '❌' }}
            </span>
            <span>{{ s.label }}</span>
          </div>
        </div>
        <!-- 操作按钮 -->
        <div class="btn-row">
          <button class="btn btn-primary" @click="handleCompress">立即压缩</button>
          <button class="btn btn-secondary" @click="handleNewSession">开新 Session</button>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup>
// 概览页逻辑
import { computed, onMounted } from 'vue'
import VChart from 'vue-echarts'
import { use } from 'echarts/core'
import { PieChart } from 'echarts/charts'
import { TooltipComponent, LegendComponent } from 'echarts/components'
import { CanvasRenderer } from 'echarts/renderers'
import { useContextStore } from '../stores/context'
import { useStrategiesStore } from '../stores/strategies'

// 注册 ECharts 组件
use([PieChart, TooltipComponent, LegendComponent, CanvasRenderer])

const contextStore = useContextStore()
const strategiesStore = useStrategiesStore()

// 计算属性
const percentage = computed(() => contextStore.contextStats.percentage || 0)
const totalTokens = computed(() => contextStore.contextStats.total_tokens || 0)
const contextSize = computed(() => contextStore.contextStats.context_size || 128000)
const savedTokens = computed(() => contextStore.contextStats.session_saved_tokens || 0)
const originalTokens = computed(() => contextStore.contextStats.session_original_tokens || 0)
const breakdown = computed(() => contextStore.contextStats.breakdown || {})

// 进度条颜色
const progressColor = computed(() => {
  const p = percentage.value
  if (p >= 92) return '#f44336'
  if (p >= 75) return '#ff9800'
  return '#4caf50'
})

// 预估剩余轮数（假设每轮平均2000 tokens）
const estimatedRounds = computed(() => {
  const remaining = contextSize.value - totalTokens.value
  const avgPerRound = 2000
  return remaining > 0 ? Math.floor(remaining / avgPerRound) : 0
})

// 预估节省费用（$0.015/1K tokens）
const estimatedSaving = computed(() => {
  return ((savedTokens.value / 1000) * 0.015).toFixed(4)
})

// 饼图配置
const pieOption = computed(() => ({
  backgroundColor: 'transparent',
  tooltip: { trigger: 'item', formatter: '{b}: {c} tokens ({d}%)' },
  legend: { bottom: 0, textStyle: { color: '#aaa' } },
  series: [{
    type: 'pie',
    radius: ['40%', '70%'],
    data: [
      { name: '系统提示', value: breakdown.value.system || 0, itemStyle: { color: '#4fc3f7' } },
      { name: '对话历史', value: breakdown.value.history || 0, itemStyle: { color: '#81c784' } },
      { name: '工具返回', value: breakdown.value.tool_results || 0, itemStyle: { color: '#ffb74d' } },
      { name: '其他', value: breakdown.value.other || 0, itemStyle: { color: '#ce93d8' } }
    ].filter(d => d.value > 0),
    label: { color: '#ccc' }
  }]
}))

// 策略启用状态列表
const strategyList = computed(() => {
  const s = strategiesStore.strategies
  return [
    { key: 'history', label: '对话历史压缩', enabled: s.history_compression?.enabled },
    { key: 'tool', label: '工具结果裁剪', enabled: s.tool_result_trimming?.enabled },
    { key: 'dedup', label: '重复内容去重', enabled: s.dedup?.enabled },
    { key: 'priority', label: '优先级淘汰', enabled: s.priority_eviction?.enabled }
  ]
})

async function handleCompress() {
  await contextStore.compressNow()
}

async function handleNewSession() {
  if (confirm('确定要开启新 Session 吗？当前上下文将被清空。')) {
    await contextStore.newSession()
  }
}

onMounted(async () => {
  await contextStore.fetchContext()
  await contextStore.fetchMessages()
  await strategiesStore.fetchStrategies()
})
</script>

<style scoped>
.overview { display: flex; flex-direction: column; gap: 16px; }
.card {
  background: #16213e;
  border-radius: 8px;
  padding: 16px;
  border: 1px solid #0f3460;
}
.card-title { color: #4fc3f7; font-size: 14px; font-weight: 600; margin-bottom: 12px; }
.progress-bar-wrap {
  background: #0f3460;
  border-radius: 4px;
  height: 20px;
  overflow: hidden;
  margin-bottom: 8px;
}
.progress-bar {
  height: 100%;
  border-radius: 4px;
  transition: width 0.5s ease, background 0.3s;
}
.progress-label { color: #aaa; font-size: 13px; }
.stat-row { display: grid; grid-template-columns: repeat(4, 1fr); gap: 12px; }
.stat-card {
  background: #16213e;
  border-radius: 8px;
  padding: 16px;
  text-align: center;
  border: 1px solid #0f3460;
}
.stat-value { font-size: 24px; font-weight: 700; color: #4fc3f7; }
.stat-label { color: #888; font-size: 12px; margin-top: 4px; }
.two-col { display: grid; grid-template-columns: 1fr 1fr; gap: 16px; }
.chart { height: 260px; }
.session-info { display: flex; flex-direction: column; gap: 8px; }
.info-row { display: flex; justify-content: space-between; align-items: center; }
.info-label { color: #888; font-size: 13px; }
.info-val { color: #e0e0e0; font-size: 13px; font-weight: 500; }
.info-val.highlight { color: #4fc3f7; font-weight: 700; }
.divider { border-top: 1px solid #0f3460; margin: 8px 0; }
.strategy-item { display: flex; align-items: center; gap: 8px; font-size: 13px; color: #ccc; }
.strategy-icon { font-size: 12px; }
.btn-row { display: flex; gap: 8px; margin-top: 16px; }
.btn {
  padding: 8px 16px;
  border-radius: 6px;
  border: none;
  cursor: pointer;
  font-size: 13px;
  font-weight: 500;
  transition: opacity 0.2s;
}
.btn:hover { opacity: 0.85; }
.btn-primary { background: #4fc3f7; color: #1a1a2e; }
.btn-secondary { background: #0f3460; color: #e0e0e0; border: 1px solid #4fc3f7; }
</style>
