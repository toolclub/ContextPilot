// 上下文状态 Pinia store
import { defineStore } from 'pinia'
import { ref } from 'vue'
import { useApi } from '../composables/useApi'

export const useContextStore = defineStore('context', () => {
  const api = useApi()

  // 当前上下文消息列表
  const messages = ref([])
  // 上下文统计信息
  const contextStats = ref({
    total_tokens: 0,
    context_size: 128000,
    percentage: 0,
    breakdown: { system: 0, history: 0, tool_results: 0, other: 0 },
    session_saved_tokens: 0,
    session_original_tokens: 0
  })
  // WebSocket 连接状态
  const isConnected = ref(false)
  // 当前 session 信息
  const currentSession = ref(null)
  // 告警列表
  const alerts = ref([])

  // 获取消息列表
  async function fetchMessages() {
    try {
      const data = await api.get('/messages')
      messages.value = data.messages || []
    } catch (e) {
      console.error('获取消息列表失败:', e)
    }
  }

  // 获取上下文统计信息
  async function fetchContext() {
    try {
      const data = await api.get('/context')
      if (data && typeof data.total_tokens !== 'undefined') {
        contextStats.value = { ...contextStats.value, ...data }
      }
    } catch (e) {
      console.error('获取上下文统计失败:', e)
    }
  }

  // WebSocket 推送的统计更新
  function updateStats(data) {
    contextStats.value = { ...contextStats.value, ...data }
  }

  // 添加告警
  function addAlert(alert) {
    alerts.value.push({ ...alert, id: Date.now() })
    // 10秒后自动移除
    setTimeout(() => {
      alerts.value = alerts.value.filter(a => a.id !== alert.id)
    }, 10000)
  }

  // 立即压缩
  async function compressNow() {
    try {
      const result = await api.post('/compress-now', {})
      await fetchMessages()
      await fetchContext()
      return result
    } catch (e) {
      console.error('立即压缩失败:', e)
    }
  }

  // 开启新 session
  async function newSession() {
    try {
      const result = await api.post('/new-session', {})
      messages.value = []
      contextStats.value = {
        total_tokens: 0,
        context_size: 128000,
        percentage: 0,
        breakdown: { system: 0, history: 0, tool_results: 0, other: 0 },
        session_saved_tokens: 0,
        session_original_tokens: 0
      }
      return result
    } catch (e) {
      console.error('开启新 session 失败:', e)
    }
  }

  // 删除消息
  async function deleteMessage(id) {
    try {
      await api.del(`/messages/${id}`)
      await fetchMessages()
    } catch (e) {
      console.error('删除消息失败:', e)
    }
  }

  // 保护/取消保护消息
  async function protectMessage(id, protect) {
    try {
      const action = protect ? 'protect' : 'unprotect'
      await api.post(`/messages/${id}/${action}`, {})
      await fetchMessages()
    } catch (e) {
      console.error('设置消息保护失败:', e)
    }
  }

  // 批量去重
  async function batchDedup() {
    try {
      const result = await api.post('/messages/batch-dedup', {})
      await fetchMessages()
      return result
    } catch (e) {
      console.error('批量去重失败:', e)
    }
  }

  return {
    messages,
    contextStats,
    isConnected,
    currentSession,
    alerts,
    fetchMessages,
    fetchContext,
    updateStats,
    addAlert,
    compressNow,
    newSession,
    deleteMessage,
    protectMessage,
    batchDedup
  }
})
