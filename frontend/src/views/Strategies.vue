<template>
  <!-- 压缩策略配置页面 -->
  <div class="strategies-page">
    <!-- 预设选择器 -->
    <div class="card">
      <div class="card-title">快速预设</div>
      <div class="preset-row">
        <button
          v-for="preset in presets"
          :key="preset.name"
          :class="['preset-btn', { active: currentPreset === preset.name }]"
          @click="handleApplyPreset(preset.name)"
        >{{ preset.label }}</button>
        <button
          :class="['preset-btn', { active: currentPreset === 'custom' }]"
        >自定义</button>
      </div>
    </div>

    <!-- 对话历史压缩 -->
    <div class="card">
      <div class="card-header">
        <div class="card-title">对话历史压缩</div>
        <label class="toggle">
          <input type="checkbox" v-model="s.history_compression.enabled" @change="debounceSave" />
          <span class="slider"></span>
        </label>
      </div>
      <div v-if="s.history_compression.enabled" class="params">
        <div class="param-row">
          <label>保留最近轮数</label>
          <input type="range" min="1" max="20"
            v-model.number="s.history_compression.keep_recent_turns"
            @input="debounceSave" />
          <span class="val">{{ s.history_compression.keep_recent_turns }}</span>
        </div>
        <div class="param-row">
          <label>摘要字符数</label>
          <input type="range" min="50" max="500" step="10"
            v-model.number="s.history_compression.summary_max_chars"
            @input="debounceSave" />
          <span class="val">{{ s.history_compression.summary_max_chars }}</span>
        </div>
        <div class="param-row">
          <label>代码折叠阈值（行）</label>
          <input type="range" min="5" max="50"
            v-model.number="s.history_compression.code_block_threshold"
            @input="debounceSave" />
          <span class="val">{{ s.history_compression.code_block_threshold }}</span>
        </div>
        <div class="param-row tags-row">
          <label>保护关键词</label>
          <div class="tags">
            <span
              v-for="(kw, i) in s.history_compression.preserve_keywords"
              :key="i"
              class="tag"
            >{{ kw }}<span class="tag-del" @click="removeKeyword(i)">×</span></span>
            <input
              class="tag-input"
              v-model="newKeyword"
              placeholder="添加关键词..."
              @keyup.enter="addKeyword"
            />
          </div>
        </div>
      </div>
    </div>

    <!-- 工具结果裁剪 -->
    <div class="card">
      <div class="card-header">
        <div class="card-title">工具结果裁剪</div>
        <label class="toggle">
          <input type="checkbox" v-model="s.tool_result_trimming.enabled" @change="debounceSave" />
          <span class="slider"></span>
        </label>
      </div>
      <div v-if="s.tool_result_trimming.enabled" class="params">
        <div class="param-row">
          <label>代码文件最大行数</label>
          <input type="number" min="20" max="1000"
            v-model.number="s.tool_result_trimming.code_file.max_lines"
            @input="debounceSave" class="num-input" />
        </div>
        <div class="param-row">
          <label>命令输出保留头部行数</label>
          <input type="number" min="5" max="200"
            v-model.number="s.tool_result_trimming.command_output.head_lines"
            @input="debounceSave" class="num-input" />
        </div>
        <div class="param-row">
          <label>命令输出保留尾部行数</label>
          <input type="number" min="5" max="200"
            v-model.number="s.tool_result_trimming.command_output.tail_lines"
            @input="debounceSave" class="num-input" />
        </div>
      </div>
    </div>

    <!-- 重复内容去重 -->
    <div class="card">
      <div class="card-header">
        <div class="card-title">重复内容去重</div>
        <label class="toggle">
          <input type="checkbox" v-model="s.dedup.enabled" @change="debounceSave" />
          <span class="slider"></span>
        </label>
      </div>
      <div v-if="s.dedup.enabled" class="params">
        <div class="checkbox-row">
          <label><input type="checkbox" v-model="s.dedup.exact_match" @change="debounceSave" /> 完全相同内容去重</label>
        </div>
        <div class="checkbox-row">
          <label><input type="checkbox" v-model="s.dedup.same_file" @change="debounceSave" /> 同文件多次读取去重</label>
        </div>
        <div class="checkbox-row">
          <label><input type="checkbox" v-model="s.dedup.similar_content" @change="debounceSave" /> 相似内容去重（实验性）</label>
        </div>
      </div>
    </div>

    <!-- 优先级淘汰 -->
    <div class="card">
      <div class="card-header">
        <div class="card-title">优先级淘汰</div>
        <label class="toggle">
          <input type="checkbox" v-model="s.priority_eviction.enabled" @change="debounceSave" />
          <span class="slider"></span>
        </label>
      </div>
      <div v-if="s.priority_eviction.enabled" class="params">
        <div class="param-row">
          <label>Level 1 触发阈值</label>
          <input type="range" min="0.5" max="0.95" step="0.05"
            v-model.number="s.priority_eviction.thresholds.level1"
            @input="debounceSave" />
          <span class="val">{{ Math.round(s.priority_eviction.thresholds.level1 * 100) }}%</span>
        </div>
        <div class="param-row">
          <label>Level 2 触发阈值</label>
          <input type="range" min="0.6" max="0.98" step="0.05"
            v-model.number="s.priority_eviction.thresholds.level2"
            @input="debounceSave" />
          <span class="val">{{ Math.round(s.priority_eviction.thresholds.level2 * 100) }}%</span>
        </div>
        <div class="param-row">
          <label>Level 3 触发阈值</label>
          <input type="range" min="0.7" max="0.99" step="0.05"
            v-model.number="s.priority_eviction.thresholds.level3"
            @input="debounceSave" />
          <span class="val">{{ Math.round(s.priority_eviction.thresholds.level3 * 100) }}%</span>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup>
// 压缩策略页逻辑
import { ref, computed, onMounted, watch } from 'vue'
import { useStrategiesStore } from '../stores/strategies'

const strategiesStore = useStrategiesStore()
const presets = computed(() => strategiesStore.presets)
const currentPreset = ref('balanced')
const newKeyword = ref('')

// 深拷贝策略配置，用于响应式编辑
const s = ref({
  history_compression: {
    enabled: true,
    keep_recent_turns: 8,
    summary_max_chars: 150,
    code_block_threshold: 10,
    preserve_keywords: []
  },
  tool_result_trimming: {
    enabled: true,
    code_file: { max_lines: 150 },
    command_output: { head_lines: 30, tail_lines: 30 }
  },
  dedup: { enabled: true, exact_match: true, same_file: true, similar_content: false },
  priority_eviction: {
    enabled: true,
    thresholds: { level1: 0.75, level2: 0.85, level3: 0.92 }
  }
})

// 监听 store 变化，同步到本地
watch(() => strategiesStore.strategies, (newVal) => {
  if (newVal && Object.keys(newVal).length > 0) {
    s.value = JSON.parse(JSON.stringify(newVal))
    currentPreset.value = newVal.active_preset || 'custom'
  }
}, { deep: true })

// 防抖保存（500ms）
let saveTimer = null
function debounceSave() {
  if (saveTimer) clearTimeout(saveTimer)
  saveTimer = setTimeout(() => {
    strategiesStore.updateStrategies({ ...s.value, active_preset: 'custom' })
  }, 500)
}

// 应用预设
async function handleApplyPreset(name) {
  await strategiesStore.applyPreset(name)
  currentPreset.value = name
}

// 添加关键词
function addKeyword() {
  const kw = newKeyword.value.trim()
  if (kw && !s.value.history_compression.preserve_keywords.includes(kw)) {
    s.value.history_compression.preserve_keywords.push(kw)
    debounceSave()
  }
  newKeyword.value = ''
}

// 移除关键词
function removeKeyword(index) {
  s.value.history_compression.preserve_keywords.splice(index, 1)
  debounceSave()
}

onMounted(async () => {
  await strategiesStore.fetchStrategies()
  await strategiesStore.fetchPresets()
})
</script>

<style scoped>
.strategies-page { display: flex; flex-direction: column; gap: 14px; }
.card { background: #16213e; border-radius: 8px; padding: 16px; border: 1px solid #0f3460; }
.card-header { display: flex; justify-content: space-between; align-items: center; margin-bottom: 12px; }
.card-title { color: #4fc3f7; font-size: 14px; font-weight: 600; }
.preset-row { display: flex; gap: 10px; flex-wrap: wrap; }
.preset-btn {
  padding: 7px 18px; border-radius: 20px; border: 1px solid #0f3460;
  background: #0f3460; color: #ccc; cursor: pointer; font-size: 13px; transition: all 0.2s;
}
.preset-btn:hover { border-color: #4fc3f7; color: #4fc3f7; }
.preset-btn.active { background: #4fc3f7; color: #1a1a2e; border-color: #4fc3f7; font-weight: 600; }
.params { display: flex; flex-direction: column; gap: 12px; }
.param-row { display: flex; align-items: center; gap: 12px; }
.param-row label { color: #888; font-size: 13px; min-width: 160px; }
.param-row input[type=range] { flex: 1; accent-color: #4fc3f7; }
.val { color: #4fc3f7; font-size: 13px; min-width: 40px; text-align: right; font-family: monospace; }
.num-input {
  width: 80px; background: #0f3460; border: 1px solid #1a4a80;
  border-radius: 4px; color: #e0e0e0; padding: 4px 8px; font-size: 13px;
}
.checkbox-row label { display: flex; align-items: center; gap: 8px; color: #ccc; font-size: 13px; cursor: pointer; }
.checkbox-row input { accent-color: #4fc3f7; }
.tags-row { flex-wrap: wrap; align-items: flex-start; }
.tags { display: flex; flex-wrap: wrap; gap: 6px; flex: 1; }
.tag {
  display: inline-flex; align-items: center; gap: 4px;
  background: #0f3460; color: #4fc3f7; border-radius: 12px;
  padding: 3px 10px; font-size: 12px;
}
.tag-del { cursor: pointer; color: #888; font-size: 14px; }
.tag-del:hover { color: #f44336; }
.tag-input {
  background: #0f3460; border: 1px dashed #4fc3f7; border-radius: 12px;
  color: #e0e0e0; padding: 3px 10px; font-size: 12px; outline: none; width: 120px;
}
/* Toggle 开关 */
.toggle { position: relative; display: inline-block; width: 44px; height: 24px; }
.toggle input { display: none; }
.slider {
  position: absolute; inset: 0; background: #0f3460;
  border-radius: 24px; cursor: pointer; transition: 0.3s;
  border: 1px solid #1a4a80;
}
.slider::before {
  content: ''; position: absolute; width: 18px; height: 18px;
  background: #888; border-radius: 50%; top: 2px; left: 2px; transition: 0.3s;
}
.toggle input:checked + .slider { background: #0a3060; border-color: #4fc3f7; }
.toggle input:checked + .slider::before { background: #4fc3f7; transform: translateX(20px); }
</style>
