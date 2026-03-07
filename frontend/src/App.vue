<template>
  <!-- ContextPilot 主框架 -->
  <div class="app">
    <!-- 顶部导航栏 -->
    <header class="navbar">
      <div class="nav-left">
        <span class="logo">ContextPilot</span>
        <span class="logo-sub">控制面板</span>
      </div>
      <div class="nav-tabs">
        <button
          v-for="tab in tabs"
          :key="tab.key"
          :class="['tab-btn', { active: activeTab === tab.key }]"
          @click="activeTab = tab.key"
        >{{ tab.label }}</button>
      </div>
      <div class="nav-right">
        <!-- WebSocket 连接状态指示器 -->
        <span class="conn-status">
          <span :class="['conn-dot', wsConnected ? 'connected' : 'disconnected']"></span>
          {{ wsConnected ? '已连接' : '未连接' }}
        </span>
        <!-- 设置按钮 -->
        <button class="icon-btn-nav" title="设置" @click="showSettings = true">⚙️</button>
      </div>
    </header>

    <!-- 上下文告警横幅（超75%时显示） -->
    <div v-if="showAlert" class="alert-banner">
      ⚠️ 上下文已使用 {{ contextPercentage }}%，建议开启新 Session 或立即压缩
      <button class="alert-close" @click="dismissAlert">×</button>
    </div>

    <!-- 主内容区 -->
    <main class="main-content">
      <Overview v-show="activeTab === 'overview'" />
      <Messages v-show="activeTab === 'messages'" />
      <Strategies v-show="activeTab === 'strategies'" />
      <History v-show="activeTab === 'history'" />
    </main>

    <!-- 设置弹窗 -->
    <div v-if="showSettings" class="modal-overlay" @click.self="showSettings = false">
      <div class="modal settings-modal">
        <div class="modal-title">全局设置</div>
        <div class="settings-form" v-if="settings">
          <div class="setting-row">
            <label>代理端口</label>
            <span class="setting-val">{{ settings.proxy_port }}</span>
          </div>
          <div class="setting-row">
            <label>目标 API</label>
            <span class="setting-val">{{ settings.target_url }}</span>
          </div>
          <div class="setting-row">
            <label>上下文告警通知</label>
            <input type="checkbox" v-model="settings.notifications.context_warn" @change="saveSettings" />
          </div>
          <div class="setting-row">
            <label>重复内容通知</label>
            <input type="checkbox" v-model="settings.notifications.duplicate_detected" @change="saveSettings" />
          </div>
        </div>
        <div class="modal-actions">
          <button class="btn btn-secondary" @click="showSettings = false">关闭</button>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup>
// 主框架逻辑：Tab 切换、WebSocket、设置弹窗
import { ref, computed, onMounted } from 'vue'
import Overview from './views/Overview.vue'
import Messages from './views/Messages.vue'
import Strategies from './views/Strategies.vue'
import History from './views/History.vue'
import { useWebSocket } from './composables/useWebSocket'
import { useContextStore } from './stores/context'
import { useApi } from './composables/useApi'

const api = useApi()
const contextStore = useContextStore()
const { isConnected: wsConnected, connect } = useWebSocket()

// Tab 列表
const tabs = [
  { key: 'overview', label: '概览' },
  { key: 'messages', label: '消息管理' },
  { key: 'strategies', label: '压缩策略' },
  { key: 'history', label: '历史记录' }
]

const activeTab = ref('overview')
const showSettings = ref(false)
const settings = ref(null)
const alertDismissed = ref(false)

// 上下文使用率
const contextPercentage = computed(() => contextStore.contextStats.percentage || 0)

// 是否显示告警横幅（超过75%且未手动关闭）
const showAlert = computed(() =>
  contextPercentage.value >= 75 && !alertDismissed.value
)

function dismissAlert() {
  alertDismissed.value = true
}

// 加载全局设置
async function loadSettings() {
  try {
    settings.value = await api.get('/settings')
  } catch (e) {
    console.error('加载设置失败:', e)
  }
}

// 保存设置
async function saveSettings() {
  try {
    await api.put('/settings', settings.value)
  } catch (e) {
    console.error('保存设置失败:', e)
  }
}

onMounted(async () => {
  // 启动 WebSocket 连接
  connect()
  // 加载设置
  await loadSettings()
})
</script>

<style>
/* 全局样式 */
* { margin: 0; padding: 0; box-sizing: border-box; }
body {
  background: #1a1a2e;
  color: #e0e0e0;
  font-family: system-ui, -apple-system, 'Segoe UI', sans-serif;
  min-width: 900px;
}
::-webkit-scrollbar { width: 6px; height: 6px; }
::-webkit-scrollbar-track { background: #0f3460; }
::-webkit-scrollbar-thumb { background: #4fc3f7; border-radius: 3px; }
</style>

<style scoped>
.app { display: flex; flex-direction: column; min-height: 100vh; }

/* 顶部导航 */
.navbar {
  display: flex;
  align-items: center;
  justify-content: space-between;
  background: #16213e;
  border-bottom: 1px solid #0f3460;
  padding: 0 20px;
  height: 52px;
  position: sticky;
  top: 0;
  z-index: 100;
}
.nav-left { display: flex; align-items: center; gap: 8px; }
.logo { color: #4fc3f7; font-size: 18px; font-weight: 700; letter-spacing: -0.5px; }
.logo-sub { color: #666; font-size: 13px; }
.nav-tabs { display: flex; gap: 4px; }
.tab-btn {
  padding: 6px 16px; border-radius: 6px; border: none;
  background: transparent; color: #888; cursor: pointer;
  font-size: 14px; transition: all 0.2s;
}
.tab-btn:hover { color: #e0e0e0; background: rgba(79, 195, 247, 0.08); }
.tab-btn.active { color: #4fc3f7; background: rgba(79, 195, 247, 0.12); font-weight: 500; }
.nav-right { display: flex; align-items: center; gap: 12px; }
.conn-status { display: flex; align-items: center; gap: 6px; font-size: 12px; color: #888; }
.conn-dot {
  width: 8px; height: 8px; border-radius: 50%;
  transition: background 0.3s;
}
.conn-dot.connected { background: #4caf50; box-shadow: 0 0 6px #4caf50; }
.conn-dot.disconnected { background: #f44336; }
.icon-btn-nav {
  background: none; border: none; cursor: pointer; font-size: 18px;
  padding: 4px; border-radius: 4px; transition: background 0.2s;
}
.icon-btn-nav:hover { background: rgba(79, 195, 247, 0.1); }

/* 告警横幅 */
.alert-banner {
  background: linear-gradient(90deg, #e65100, #ff6d00);
  color: #fff;
  padding: 8px 20px;
  display: flex;
  align-items: center;
  justify-content: space-between;
  font-size: 13px;
  font-weight: 500;
}
.alert-close {
  background: none; border: none; color: #fff; cursor: pointer;
  font-size: 18px; padding: 0 4px;
}

/* 主内容 */
.main-content {
  flex: 1;
  padding: 20px;
  max-width: 1400px;
  margin: 0 auto;
  width: 100%;
}

/* 设置弹窗 */
.modal-overlay {
  position: fixed; inset: 0; background: rgba(0,0,0,0.6);
  display: flex; align-items: center; justify-content: center; z-index: 1000;
}
.modal {
  background: #16213e; border: 1px solid #0f3460;
  border-radius: 8px; padding: 24px; min-width: 360px;
}
.settings-modal { min-width: 400px; }
.modal-title { color: #4fc3f7; font-weight: 600; font-size: 16px; margin-bottom: 16px; }
.settings-form { display: flex; flex-direction: column; gap: 14px; margin-bottom: 20px; }
.setting-row { display: flex; justify-content: space-between; align-items: center; }
.setting-row label { color: #888; font-size: 13px; }
.setting-val { color: #e0e0e0; font-size: 13px; font-family: monospace; }
.setting-row input[type=checkbox] { accent-color: #4fc3f7; width: 16px; height: 16px; }
.modal-actions { display: flex; justify-content: flex-end; }
.btn { padding: 7px 16px; border-radius: 6px; border: none; cursor: pointer; font-size: 13px; transition: opacity 0.2s; }
.btn:hover { opacity: 0.85; }
.btn-secondary { background: #0f3460; color: #e0e0e0; border: 1px solid #4fc3f7; }
</style>
