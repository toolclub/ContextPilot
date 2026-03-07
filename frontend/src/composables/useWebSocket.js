// WebSocket 连接管理，自动重连并分发消息到 store
import { ref, onUnmounted } from 'vue'
import { useContextStore } from '../stores/context'

export function useWebSocket() {
  const isConnected = ref(false)
  let ws = null
  let reconnectTimer = null

  function connect() {
    // 开发环境通过 vite proxy，生产环境直接连接
    const protocol = location.protocol === 'https:' ? 'wss:' : 'ws:'
    const wsUrl = `${protocol}//${location.host}/ws`

    try {
      ws = new WebSocket(wsUrl)

      ws.onopen = () => {
        isConnected.value = true
        console.log('[ContextPilot] WebSocket 已连接')
        // 清除重连定时器
        if (reconnectTimer) {
          clearTimeout(reconnectTimer)
          reconnectTimer = null
        }
      }

      ws.onmessage = (event) => {
        try {
          const message = JSON.parse(event.data)
          handleMessage(message)
        } catch (e) {
          console.error('[ContextPilot] 解析 WebSocket 消息失败:', e)
        }
      }

      ws.onclose = () => {
        isConnected.value = false
        console.log('[ContextPilot] WebSocket 断开，5秒后重连...')
        // 5秒后自动重连
        reconnectTimer = setTimeout(connect, 5000)
      }

      ws.onerror = (error) => {
        console.error('[ContextPilot] WebSocket 错误:', error)
        ws.close()
      }
    } catch (e) {
      console.error('[ContextPilot] WebSocket 连接失败:', e)
      reconnectTimer = setTimeout(connect, 5000)
    }
  }

  function handleMessage(message) {
    // 根据消息类型分发到对应 store
    const contextStore = useContextStore()

    switch (message.type) {
      case 'context_update':
        // 更新上下文统计信息
        contextStore.updateStats(message.data)
        break

      case 'compress_event':
        // 压缩事件，刷新消息列表
        contextStore.fetchMessages()
        break

      case 'alert':
        // 告警消息，存储到 store
        contextStore.addAlert(message.data)
        break

      default:
        console.log('[ContextPilot] 未知消息类型:', message.type)
    }
  }

  function disconnect() {
    if (reconnectTimer) {
      clearTimeout(reconnectTimer)
      reconnectTimer = null
    }
    if (ws) {
      ws.close()
      ws = null
    }
  }

  // 组件卸载时断开连接
  onUnmounted(disconnect)

  return { isConnected, connect, disconnect }
}
