// 压缩策略 Pinia store
import { defineStore } from 'pinia'
import { ref } from 'vue'
import { useApi } from '../composables/useApi'

export const useStrategiesStore = defineStore('strategies', () => {
  const api = useApi()

  // 当前策略配置
  const strategies = ref({})
  // 可用预设列表
  const presets = ref([])

  // 获取策略配置
  async function fetchStrategies() {
    try {
      const data = await api.get('/strategies')
      strategies.value = data
    } catch (e) {
      console.error('获取策略配置失败:', e)
    }
  }

  // 更新策略配置
  async function updateStrategies(newStrategies) {
    try {
      await api.put('/strategies', newStrategies)
      strategies.value = { ...newStrategies }
    } catch (e) {
      console.error('更新策略配置失败:', e)
    }
  }

  // 获取预设列表
  async function fetchPresets() {
    try {
      const data = await api.get('/strategies/presets')
      presets.value = data.presets || []
    } catch (e) {
      console.error('获取预设列表失败:', e)
    }
  }

  // 应用预设
  async function applyPreset(name) {
    try {
      const data = await api.post(`/strategies/preset/${name}`, {})
      if (data.strategies) {
        strategies.value = data.strategies
      }
      return data
    } catch (e) {
      console.error('应用预设失败:', e)
    }
  }

  return {
    strategies,
    presets,
    fetchStrategies,
    updateStrategies,
    fetchPresets,
    applyPreset
  }
})
