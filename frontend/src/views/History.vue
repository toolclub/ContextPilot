<template>
  <!-- 历史记录页面：显示 session 统计和趋势图 -->
  <div class="history-page">
    <!-- 汇总统计卡片 -->
    <div class="stat-row">
      <div class="stat-card">
        <div class="stat-value">{{ sessions.length }}</div>
        <div class="stat-label">累计 Session 数</div>
      </div>
      <div class="stat-card">
        <div class="stat-value">{{ totalSaved.toLocaleString() }}</div>
        <div class="stat-label">累计节省 Token</div>
      </div>
      <div class="stat-card">
        <div class="stat-value">{{ avgRatio }}%</div>
        <div class="stat-label">平均压缩率</div>
      </div>
    </div>

    <!-- 近7天趋势柱状图 -->
    <div class="card">
      <div class="card-title">近7天 Token 趋势</div>
      <v-chart class="chart" :option="barOption" autoresize />
    </div>

    <!-- Session 列表表格 -->
    <div class="card">
      <div class="card-header">
        <div class="card-title">Session 历史</div>
        <button class="btn btn-danger-outline" @click="handleClear">清除所有历史</button>
      </div>
      <div class="table-wrap">
        <table class="session-table">
          <thead>
            <tr>
              <th>时间</th>
              <th>模型</th>
              <th>原始 Token</th>
              <th>节省 Token</th>
              <th>压缩率</th>
              <th>请求数</th>
            </tr>
          </thead>
          <tbody>
            <tr v-for="sess in sessions" :key="sess.id">
              <td class="time">{{ formatTime(sess.start_time) }}</td>
              <td class="model">{{ sess.model || '-' }}</td>
              <td class="num">{{ (sess.original_tokens || 0).toLocaleString() }}</td>
              <td class="num saved">{{ (sess.saved_tokens || 0).toLocaleString() }}</td>
              <td class="num ratio">{{ Math.round((sess.compression_ratio || 0) * 100) }}%</td>
              <td class="num">{{ sess.total_requests || 0 }}</td>
            </tr>
          </tbody>
        </table>
        <div v-if="sessions.length === 0" class="empty">暂无历史记录</div>
      </div>
    </div>

    <!-- 清除确认弹窗 -->
    <div v-if="showConfirm" class="modal-overlay" @click.self="showConfirm = false">
      <div class="modal">
        <div class="modal-title">确认清除</div>
        <div class="modal-body">确定要清除所有历史记录吗？此操作不可撤销。</div>
        <div class="modal-actions">
          <button class="btn btn-secondary" @click="showConfirm = false">取消</button>
          <button class="btn btn-danger" @click="doClear">确认清除</button>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup>
// 历史记录页逻辑
import { ref, computed, onMounted } from 'vue'
import VChart from 'vue-echarts'
import { use } from 'echarts/core'
import { BarChart } from 'echarts/charts'
import { TooltipComponent, LegendComponent, GridComponent } from 'echarts/components'
import { CanvasRenderer } from 'echarts/renderers'
import { useApi } from '../composables/useApi'

// 注册 ECharts 组件
use([BarChart, TooltipComponent, LegendComponent, GridComponent, CanvasRenderer])

const api = useApi()
const sessions = ref([])
const showConfirm = ref(false)

// 统计计算
const totalSaved = computed(() =>
  sessions.value.reduce((sum, s) => sum + (s.saved_tokens || 0), 0)
)

const avgRatio = computed(() => {
  if (sessions.value.length === 0) return 0
  const total = sessions.value.reduce((sum, s) => sum + (s.compression_ratio || 0), 0)
  return Math.round((total / sessions.value.length) * 100)
})

// 格式化时间
function formatTime(isoStr) {
  if (!isoStr) return '-'
  try {
    const d = new Date(isoStr)
    return d.toLocaleString('zh-CN', { month: '2-digit', day: '2-digit', hour: '2-digit', minute: '2-digit' })
  } catch {
    return isoStr
  }
}

// 生成近7天的日期标签
function getLast7Days() {
  const days = []
  for (let i = 6; i >= 0; i--) {
    const d = new Date()
    d.setDate(d.getDate() - i)
    days.push(`${d.getMonth() + 1}/${d.getDate()}`)
  }
  return days
}

// 按日期统计 session 数据
function getDailyStats() {
  const days = getLast7Days()
  const consumedData = new Array(7).fill(0)
  const savedData = new Array(7).fill(0)

  sessions.value.forEach(sess => {
    if (!sess.start_time) return
    const d = new Date(sess.start_time)
    const label = `${d.getMonth() + 1}/${d.getDate()}`
    const idx = days.indexOf(label)
    if (idx >= 0) {
      consumedData[idx] += sess.original_tokens || 0
      savedData[idx] += sess.saved_tokens || 0
    }
  })

  return { days, consumedData, savedData }
}

// 柱状图配置
const barOption = computed(() => {
  const { days, consumedData, savedData } = getDailyStats()
  return {
    backgroundColor: 'transparent',
    tooltip: { trigger: 'axis', axisPointer: { type: 'shadow' } },
    legend: { bottom: 0, textStyle: { color: '#aaa' } },
    grid: { left: 60, right: 20, top: 20, bottom: 50 },
    xAxis: { type: 'category', data: days, axisLabel: { color: '#888' }, axisLine: { lineStyle: { color: '#0f3460' } } },
    yAxis: { type: 'value', axisLabel: { color: '#888', formatter: v => v >= 1000 ? `${(v/1000).toFixed(0)}K` : v }, splitLine: { lineStyle: { color: '#0f3460' } } },
    series: [
      { name: 'Token 消耗', type: 'bar', data: consumedData, itemStyle: { color: '#4fc3f7' }, barMaxWidth: 30 },
      { name: '节省 Token', type: 'bar', data: savedData, itemStyle: { color: '#81c784' }, barMaxWidth: 30 }
    ]
  }
})

async function fetchSessions() {
  try {
    const data = await api.get('/sessions')
    sessions.value = data.sessions || []
  } catch (e) {
    console.error('获取 session 列表失败:', e)
  }
}

function handleClear() {
  showConfirm.value = true
}

async function doClear() {
  try {
    await api.del('/sessions')
    sessions.value = []
    showConfirm.value = false
  } catch (e) {
    console.error('清除历史失败:', e)
  }
}

onMounted(fetchSessions)
</script>

<style scoped>
.history-page { display: flex; flex-direction: column; gap: 16px; }
.stat-row { display: grid; grid-template-columns: repeat(3, 1fr); gap: 12px; }
.stat-card { background: #16213e; border-radius: 8px; padding: 20px; text-align: center; border: 1px solid #0f3460; }
.stat-value { font-size: 28px; font-weight: 700; color: #4fc3f7; }
.stat-label { color: #888; font-size: 12px; margin-top: 6px; }
.card { background: #16213e; border-radius: 8px; padding: 16px; border: 1px solid #0f3460; }
.card-header { display: flex; justify-content: space-between; align-items: center; margin-bottom: 12px; }
.card-title { color: #4fc3f7; font-size: 14px; font-weight: 600; margin-bottom: 12px; }
.chart { height: 220px; }
.table-wrap { overflow-x: auto; }
.session-table { width: 100%; border-collapse: collapse; }
.session-table th {
  background: #0f3460; padding: 10px 12px; text-align: left;
  color: #4fc3f7; font-size: 12px; font-weight: 600;
}
.session-table td { padding: 8px 12px; border-bottom: 1px solid #0f3460; font-size: 13px; color: #ccc; }
.session-table tr:hover td { background: rgba(79, 195, 247, 0.05); }
.time { color: #888; font-family: monospace; font-size: 12px; }
.model { color: #ce93d8; font-size: 12px; }
.num { font-family: monospace; color: #e0e0e0; }
.saved { color: #81c784; }
.ratio { color: #ffb74d; }
.empty { padding: 30px; text-align: center; color: #666; }
.btn { padding: 7px 14px; border-radius: 6px; border: none; cursor: pointer; font-size: 13px; transition: opacity 0.2s; }
.btn:hover { opacity: 0.85; }
.btn-danger-outline { background: transparent; color: #ef5350; border: 1px solid #ef5350; }
.btn-danger-outline:hover { background: rgba(239,83,80,0.1); }
.btn-secondary { background: #0f3460; color: #e0e0e0; border: 1px solid #4fc3f7; }
.btn-danger { background: #c62828; color: #fff; }
.modal-overlay { position: fixed; inset: 0; background: rgba(0,0,0,0.6); display: flex; align-items: center; justify-content: center; z-index: 1000; }
.modal { background: #16213e; border: 1px solid #0f3460; border-radius: 8px; padding: 24px; min-width: 300px; }
.modal-title { color: #4fc3f7; font-weight: 600; margin-bottom: 12px; }
.modal-body { color: #ccc; font-size: 13px; margin-bottom: 20px; }
.modal-actions { display: flex; justify-content: flex-end; gap: 8px; }
</style>
