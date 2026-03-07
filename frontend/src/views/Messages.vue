<template>
  <!-- 消息管理页面：查看和操作当前上下文中的消息 -->
  <div class="messages-page">
    <!-- 头部信息和批量操作 -->
    <div class="header-bar">
      <div class="header-info">
        <span class="count">共 {{ messages.length }} 条消息</span>
        <span class="token-total">合计 {{ totalTokens.toLocaleString() }} tokens</span>
      </div>
      <div class="header-actions">
        <button class="btn btn-secondary" @click="handleBatchDedup">批量去重</button>
        <button class="btn btn-secondary" @click="refresh">刷新</button>
      </div>
    </div>

    <!-- 消息列表表格 -->
    <div class="table-wrap">
      <table class="msg-table">
        <thead>
          <tr>
            <th>#</th>
            <th>角色</th>
            <th>Tokens</th>
            <th>内容预览</th>
            <th>操作</th>
          </tr>
        </thead>
        <tbody>
          <template v-for="msg in messages" :key="msg.id">
            <tr :class="{ protected: msg.protected }">
              <td class="idx">{{ msg.id + 1 }}</td>
              <td>
                <span :class="['role-badge', 'role-' + msg.role]">
                  {{ roleLabel(msg.role) }}
                </span>
                <span v-if="msg.protected" class="lock-icon" title="已保护">🔒</span>
              </td>
              <td class="tokens">{{ msg.tokens.toLocaleString() }}</td>
              <td class="preview" @click="toggleExpand(msg.id)">
                {{ msg.preview }}
              </td>
              <td class="actions">
                <button
                  class="icon-btn"
                  :title="msg.protected ? '取消保护' : '保护'"
                  @click="handleProtect(msg)"
                >{{ msg.protected ? '🔓' : '🔒' }}</button>
                <button
                  class="icon-btn del"
                  title="删除"
                  @click="handleDelete(msg)"
                >🗑️</button>
              </td>
            </tr>
            <!-- 展开行：显示完整内容 -->
            <tr v-if="expandedIds.has(msg.id)" class="expand-row">
              <td colspan="5">
                <div class="expand-content">{{ getFullContent(msg) }}</div>
              </td>
            </tr>
          </template>
        </tbody>
      </table>
      <div v-if="messages.length === 0" class="empty">
        暂无消息，等待 AI 工具发起请求...
      </div>
    </div>

    <!-- 删除确认弹窗 -->
    <div v-if="confirmMsg" class="modal-overlay" @click.self="confirmMsg = null">
      <div class="modal">
        <div class="modal-title">确认删除</div>
        <div class="modal-body">确定要删除第 {{ confirmMsg.id + 1 }} 条消息吗？此操作不可撤销。</div>
        <div class="modal-actions">
          <button class="btn btn-secondary" @click="confirmMsg = null">取消</button>
          <button class="btn btn-danger" @click="doDelete">确认删除</button>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup>
// 消息管理页逻辑
import { ref, computed, onMounted } from 'vue'
import { useContextStore } from '../stores/context'

const contextStore = useContextStore()
const messages = computed(() => contextStore.messages)
const expandedIds = ref(new Set())
const confirmMsg = ref(null)

// 计算总 token 数
const totalTokens = computed(() =>
  messages.value.reduce((sum, m) => sum + (m.tokens || 0), 0)
)

// 角色标签映射
function roleLabel(role) {
  const map = { system: 'SYS', user: 'USER', assistant: 'ASST', tool: 'TOOL' }
  return map[role] || role.toUpperCase().slice(0, 4)
}

// 切换展开状态
function toggleExpand(id) {
  if (expandedIds.value.has(id)) {
    expandedIds.value.delete(id)
  } else {
    expandedIds.value.add(id)
  }
}

// 获取完整内容（从 preview 扩展，实际可从 store 获取）
function getFullContent(msg) {
  return msg.preview || '[内容不可预览]'
}

async function refresh() {
  await contextStore.fetchMessages()
}

async function handleBatchDedup() {
  const result = await contextStore.batchDedup()
  if (result) {
    alert(`去重完成，节省 ${result.saved_tokens || 0} tokens`)
  }
}

function handleProtect(msg) {
  contextStore.protectMessage(msg.id, !msg.protected)
}

function handleDelete(msg) {
  confirmMsg.value = msg
}

async function doDelete() {
  if (confirmMsg.value) {
    await contextStore.deleteMessage(confirmMsg.value.id)
    confirmMsg.value = null
  }
}

onMounted(async () => {
  await contextStore.fetchMessages()
})
</script>

<style scoped>
.messages-page { display: flex; flex-direction: column; gap: 12px; }
.header-bar {
  display: flex;
  justify-content: space-between;
  align-items: center;
  background: #16213e;
  border-radius: 8px;
  padding: 12px 16px;
  border: 1px solid #0f3460;
}
.header-info { display: flex; gap: 16px; align-items: center; }
.count { color: #4fc3f7; font-weight: 600; }
.token-total { color: #888; font-size: 13px; }
.header-actions { display: flex; gap: 8px; }
.table-wrap {
  background: #16213e;
  border-radius: 8px;
  border: 1px solid #0f3460;
  overflow: hidden;
}
.msg-table { width: 100%; border-collapse: collapse; }
.msg-table th {
  background: #0f3460;
  padding: 10px 12px;
  text-align: left;
  color: #4fc3f7;
  font-size: 12px;
  font-weight: 600;
}
.msg-table td {
  padding: 8px 12px;
  border-bottom: 1px solid #0f3460;
  font-size: 13px;
  color: #ccc;
}
.msg-table tr:hover td { background: rgba(79, 195, 247, 0.05); }
.msg-table tr.protected td { background: rgba(79, 195, 247, 0.03); }
.idx { color: #666; width: 40px; }
.tokens { color: #ffb74d; font-family: monospace; }
.preview { cursor: pointer; max-width: 400px; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
.preview:hover { color: #4fc3f7; }
.actions { display: flex; gap: 6px; width: 80px; }
.icon-btn {
  background: none;
  border: 1px solid #0f3460;
  border-radius: 4px;
  cursor: pointer;
  padding: 3px 6px;
  font-size: 14px;
  transition: border-color 0.2s;
}
.icon-btn:hover { border-color: #4fc3f7; }
.icon-btn.del:hover { border-color: #f44336; }
.lock-icon { margin-left: 4px; font-size: 12px; }
.expand-row td { padding: 0; }
.expand-content {
  padding: 12px 16px;
  background: #0a0a1a;
  font-family: monospace;
  font-size: 12px;
  color: #aaa;
  white-space: pre-wrap;
  max-height: 300px;
  overflow-y: auto;
  border-top: 1px solid #0f3460;
}
.empty { padding: 40px; text-align: center; color: #666; }
/* 角色颜色标签 */
.role-badge {
  display: inline-block;
  padding: 2px 8px;
  border-radius: 4px;
  font-size: 11px;
  font-weight: 600;
}
.role-system { background: #1a237e; color: #90caf9; }
.role-user { background: #1b5e20; color: #a5d6a7; }
.role-assistant { background: #4a148c; color: #ce93d8; }
.role-tool { background: #e65100; color: #ffcc80; }
/* 按钮 */
.btn { padding: 7px 14px; border-radius: 6px; border: none; cursor: pointer; font-size: 13px; transition: opacity 0.2s; }
.btn:hover { opacity: 0.85; }
.btn-secondary { background: #0f3460; color: #e0e0e0; border: 1px solid #4fc3f7; }
.btn-danger { background: #c62828; color: #fff; }
/* 弹窗 */
.modal-overlay {
  position: fixed; inset: 0; background: rgba(0,0,0,0.6);
  display: flex; align-items: center; justify-content: center; z-index: 1000;
}
.modal { background: #16213e; border: 1px solid #0f3460; border-radius: 8px; padding: 24px; min-width: 300px; }
.modal-title { color: #4fc3f7; font-weight: 600; margin-bottom: 12px; }
.modal-body { color: #ccc; font-size: 13px; margin-bottom: 20px; }
.modal-actions { display: flex; justify-content: flex-end; gap: 8px; }
</style>
