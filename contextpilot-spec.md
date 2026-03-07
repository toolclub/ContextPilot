# ContextPilot — 产品需求规格文档 (PRD)

> 开源的 AI 编码上下文智能压缩与监控引擎
> 解决 Claude Code / Cursor / OpenCode / Codex 等工具的上下文窗口爆炸问题

---

## 1. 项目概述

### 1.1 一句话定义

ContextPilot 是一个纯本地运行的透明代理工具，拦截 AI 编码工具与 LLM API 之间的请求，**自动压缩上下文、去除冗余、智能裁剪**，同时提供 Web 控制面板让用户可视化管理压缩策略。无需注册、无需认证，`git clone` 下来一个脚本启动即用。

### 1.2 核心原则

- **git clone 即用**：克隆仓库 → 运行 `start.sh` / `start.bat` → 立即工作
- **Web UI 驱动**：所有压缩策略在网页上选择、调整、开关，不用编辑任何配置文件
- **纯本地**：所有数据处理在本机完成，代码和对话内容不离开用户电脑
- **完全透明**：不存储、不上传、不修改用户的 API key，只做请求中转和上下文优化
- **JSON 存储**：所有数据（策略配置、session 统计、压缩日志）以 JSON 文件存储在项目目录内，可读可编辑可 git 管理

### 1.3 核心问题

当前所有 AI 编码工具用户面临的最高频痛点：

- 对话历史无限膨胀，聊 15-20 分钟就可能占满上下文窗口
- 工具返回结果（读文件、执行命令）体积巨大，一次读取 500 行代码就消耗大量 token
- 同一文件被重复读取多次，每次完整内容都留在上下文中
- 系统提示 + MCP tool schema 每次请求固定消耗约 10K token
- 自动压缩（auto-compact）是黑盒，触发时机不可控，压缩后丢失关键上下文
- 开发者对上下文内部状态完全不可见，无法主动管理

### 1.4 解决方案

```
AI 编码工具 (Claude Code / Cursor / OpenCode / ...)
  │
  │  工具自带 API key 在 header 中
  ▼
ContextPilot 本地代理 (localhost:8090)
┌─────────────────────────────────────┐
│  1. 拦截请求（读取 body，不碰 header）│
│  2. 分析上下文构成                    │
│  3. 按 Web UI 中选择的策略执行压缩    │
│  4. 原样透传 header（含 API key）     │
│  5. 转发优化后的请求到目标地址         │
│  6. WebSocket 推送实时数据到控制面板   │
└─────────────────────────────────────┘
  │                  │
  ▼                  ▼
真实 LLM API       Web 控制面板
                   (localhost:3000)
                   用户在此操作策略
```

### 1.5 工作原理

1. 用户把 AI 工具的 base URL 指向 `localhost:8090`
2. AI 工具发请求时自带 `Authorization` header 和目标路径
3. ContextPilot 通过路径自动识别 API 类型（`/v1/messages` → Anthropic，`/v1/chat/completions` → OpenAI）
4. 只读取 request body 中的 `messages` 数组，按用户在 Web UI 中启用的策略做压缩
5. 所有 header（含 API key）原样透传，从不读取、不记录、不存储
6. 用户在 Web 控制面板上实时查看上下文状态、切换策略、手动操作消息

### 1.6 技术栈

| 层级 | 技术选型 | 说明 |
|------|---------|------|
| 后端 | Python 3.11+ | 代理核心与压缩引擎 |
| Web 框架 | FastAPI | 异步反向代理 + WebSocket + REST API |
| ASGI 服务器 | Uvicorn | 高性能异步服务 |
| HTTP 客户端 | httpx | 异步转发请求 |
| Token 计数 | tiktoken | 精确 token 计数 |
| 代码解析 | tree-sitter | 多语言 AST 解析，智能裁剪 |
| 数据存储 | JSON 文件 | 零依赖，人类可读，存在项目 `data/` 目录 |
| 前端 | Vue 3 + Vite | Web 控制面板 |
| 图表 | ECharts | 上下文用量可视化 |
| 实时通信 | WebSocket | 后端推送实时数据到前端 |

---

## 2. 启动方式

### 2.1 获取项目

```bash
git clone https://github.com/xxx/contextpilot.git
cd contextpilot
```

### 2.2 一键启动

**macOS / Linux：**

```bash
./start.sh --target https://api.anthropic.com
```

**Windows：**

```cmd
start.bat --target https://api.anthropic.com
```

### 2.3 启动脚本做的事

```bash
#!/bin/bash
# start.sh 内部逻辑：

# 1. 检查 Python 版本 >= 3.11
# 2. 如果 .venv 不存在，自动创建虚拟环境
# 3. 自动安装依赖 (pip install -r requirements.txt)
# 4. 如果 frontend/dist 不存在，自动构建前端 (npm install && npm run build)
# 5. 启动 FastAPI 服务

python -m contextpilot.main "$@"
```

用户不需要手动装依赖、不需要懂 Python、不需要懂 npm。脚本全自动处理。

### 2.4 启动输出

```
🚀 ContextPilot v0.1.0
📡 代理运行在: http://localhost:8090
📊 控制面板: http://localhost:3000 (已在浏览器中打开)
🎯 目标 API: https://api.anthropic.com
⚡ 压缩引擎: 已启用

下一步: 将你的 AI 工具 base URL 设为 http://localhost:8090
  Claude Code:  export ANTHROPIC_BASE_URL=http://localhost:8090
  Cursor:       在设置中修改 API base URL
  OpenCode:     export OPENAI_BASE_URL=http://localhost:8090
```

### 2.5 常用启动参数

```bash
# 不同 API 目标
./start.sh --target https://api.anthropic.com   # Claude
./start.sh --target https://api.openai.com       # OpenAI
./start.sh --target http://localhost:11434        # Ollama

# 自定义端口
./start.sh --target https://api.anthropic.com --port 9090 --dashboard-port 4000

# 不自动打开浏览器
./start.sh --target https://api.anthropic.com --no-browser
```

---

## 3. Web 控制面板

> **这是产品的核心交互界面。** 所有压缩策略的选择、调整、开关都在这里完成，用户不需要编辑任何文件。

### 3.1 页面结构

```
┌─────────────────────────────────────────────────────┐
│  ContextPilot 控制面板                    [⚙ 设置]   │
│  ┌──────┬──────────┬──────────┬──────────┐          │
│  │ 概览 │ 消息管理  │ 压缩策略  │ 历史记录  │          │
│  └──────┴──────────┴──────────┴──────────┘          │
│                                                     │
│  (当前 Tab 内容区)                                    │
└─────────────────────────────────────────────────────┘
```

---

### 3.2 Tab 1: 概览

实时显示当前 session 的上下文健康状态。

```
┌───────────────────────────────────────────────────────┐
│                                                       │
│  上下文使用量: 156,432 / 200,000 tokens (78%)          │
│  ████████████████████████████░░░░░░░░░               │
│  ┌──────────┐  ┌──────────┐  ┌──────────┐            │
│  │  🟢 正常  │  │  ⚠️ 警告  │  │  🔴 危险  │            │
│  │  < 75%   │  │ 75%-92%  │  │  > 92%   │            │
│  └──────────┘  └──────────┘  └──────────┘            │
│                                                       │
│  ┌─ 占用分布 ──────────────────────────┐              │
│  │ ■ 系统提示      9,600 tokens  (6%)  │              │
│  │ ■ Tool Schema  18,200 tokens  (12%) │              │
│  │ ■ 对话历史     89,400 tokens  (57%) │ ← 最大占用   │
│  │ ■ 工具返回     32,100 tokens  (21%) │              │
│  │ ■ 其他          7,132 tokens  (4%)  │              │
│  └─────────────────────────────────────┘              │
│                                                       │
│  预估剩余: 约 3-4 轮对话                                │
│  已启用策略: 历史压缩 ✅  去重 ✅  代码裁剪 ❌            │
│  本次 session 已节省: 48,200 tokens (省了约 $0.72)      │
│                                                       │
│  [🗜 立即压缩一次]  [🔄 开新 session]                    │
│                                                       │
└───────────────────────────────────────────────────────┘
```

**操作按钮**：

- **立即压缩一次**：不等自动触发，手动按一下立刻对当前上下文执行所有已启用策略
- **开新 session**：标记当前 session 结束，后续请求作为新 session 统计

---

### 3.3 Tab 2: 消息管理

逐条展示当前上下文中的每条消息，用户可以**对单条消息手动操作**。

```
┌───────────────────────────────────────────────────────┐
│  当前上下文: 20 条消息, 156,432 tokens                  │
│  [全选] [批量折叠代码块] [批量去重]                       │
│                                                       │
│  ┌─────┬──────┬────────┬───────────────┬──────────┐   │
│  │  #  │ 角色  │ Token  │ 内容预览       │ 操作     │   │
│  ├─────┼──────┼────────┼───────────────┼──────────┤   │
│  │  1  │ sys  │  9,600 │ [系统提示]     │ 🔒 锁定   │   │
│  │  5  │ tool │ 12,300 │ 读取 routes.py │ [裁剪▼]  │   │
│  │  8  │ asst │  3,200 │ 我来帮你修改.. │ [折叠▼]  │   │
│  │  9  │ tool │ 11,800 │ 读取 routes.py │ ⚠️重复    │   │
│  │     │      │        │              │ [去重▼]  │   │
│  │ 12  │ user │    180 │ 再把测试改一下 │ [保护▼]  │   │
│  │ 13  │ asst │  5,400 │ 好的我来修改.. │ [折叠▼]  │   │
│  └─────┴──────┴────────┴───────────────┴──────────┘   │
│                                                       │
└───────────────────────────────────────────────────────┘
```

**单条消息操作菜单（点击操作列的下拉按钮）**：

| 操作 | 说明 |
|------|------|
| **裁剪** | 对工具返回的大块内容（文件/命令输出），按当前策略裁剪，预览裁剪后效果再确认 |
| **折叠代码块** | 将消息中的代码块替换为签名摘要，显示节省多少 token |
| **去重** | 检测到重复内容时出现，点击后只保留最新版本 |
| **保护** | 标记为"不可压缩"，任何自动策略都不会碰这条消息 |
| **删除** | 从上下文中完全移除这条消息（下次请求生效） |
| **查看详情** | 展开查看完整消息内容和 token 明细 |

**批量操作**：

- 勾选多条消息后可以批量折叠、批量删除
- "批量去重"按钮：一键处理所有检测到的重复内容
- "批量折叠代码块"：一键折叠所有超过阈值的代码块

---

### 3.4 Tab 3: 压缩策略

**这是核心页面。** 用户在这里选择、开关、调参所有压缩策略，不需要编辑任何配置文件。

```
┌───────────────────────────────────────────────────────┐
│  压缩策略                    [恢复默认] [导出配置]       │
│                                                       │
│  ┌─ 💡 策略预设 ────────────────────────────────────┐  │
│  │  ○ 保守模式 — 只去重和折叠明显冗余，最大保留上下文   │  │
│  │  ● 均衡模式 — 推荐，平衡压缩率与信息保留（默认）    │  │
│  │  ○ 激进模式 — 最大压缩，适合上下文经常爆的用户      │  │
│  │  ○ 自定义   — 下方手动调整每个策略                  │  │
│  └──────────────────────────────────────────────────┘  │
│                                                       │
│  ┌─ 策略 1: 对话历史压缩 ──────────── [开关: ✅ ON] ─┐  │
│  │                                                   │  │
│  │  保留最近完整对话轮数:  [====●======] 8 轮          │  │
│  │  早期消息保留字符数:    [====●======] 150 字符      │  │
│  │  代码块折叠阈值:       [====●======] 10 行以上折叠  │  │
│  │                                                   │  │
│  │  保护关键词 (含这些词的消息不压缩):                   │  │
│  │  [error] [bug] [fix] [important] [+ 添加]          │  │
│  │                                                   │  │
│  │  预估效果: 当前可节省约 28,000 tokens               │  │
│  └───────────────────────────────────────────────────┘  │
│                                                       │
│  ┌─ 策略 2: 工具结果裁剪 ──────────── [开关: ✅ ON] ─┐  │
│  │                                                   │  │
│  │  代码文件:                                         │  │
│  │    裁剪后最大行数:      [====●======] 150 行        │  │
│  │    函数体折叠阈值:      [====●======] 20 行以上     │  │
│  │    ☑ 保留函数签名  ☑ 保留 import  ☑ 保留 docstring │  │
│  │                                                   │  │
│  │  命令输出:                                         │  │
│  │    最大行数:           [====●======] 100 行         │  │
│  │    保留头部:           [====●======] 30 行          │  │
│  │    保留尾部:           [====●======] 30 行          │  │
│  │    ☑ 错误输出完整保留                               │  │
│  │                                                   │  │
│  │  JSON: 值最大长度     [====●======] 100 字符        │  │
│  │  日志: ☑ 只保留 ERROR/WARN  尾部保留 20 行          │  │
│  │                                                   │  │
│  │  预估效果: 当前可节省约 15,000 tokens               │  │
│  └───────────────────────────────────────────────────┘  │
│                                                       │
│  ┌─ 策略 3: 重复内容去重 ──────────── [开关: ✅ ON] ─┐  │
│  │                                                   │  │
│  │  ☑ 精确重复去重 (hash 完全相同)                     │  │
│  │  ☑ 同文件多次读取去重 (只保留最新版本)               │  │
│  │  ☐ 相似内容合并 (相似度阈值: 90%)                   │  │
│  │                                                   │  │
│  │  当前检测到: 3 处重复, 可节省约 18,000 tokens       │  │
│  │  [立即去重]                                        │  │
│  └───────────────────────────────────────────────────┘  │
│                                                       │
│  ┌─ 策略 4: 优先级淘汰 ──────────── [开关: ✅ ON] ──┐  │
│  │                                                   │  │
│  │  自动压缩触发阈值:                                  │  │
│  │    Level 1 (轻度): 上下文 > [===●=====] 75%       │  │
│  │    Level 2 (中度): 上下文 > [====●====] 85%       │  │
│  │    Level 3 (重度): 上下文 > [=====●===] 92%       │  │
│  │                                                   │  │
│  │  淘汰顺序 (拖拽排序, 从上往下先被淘汰):              │  │
│  │    ⣿ 早期对话历史                                  │  │
│  │    ⣿ MCP tool schema                              │  │
│  │    ⣿ 工具调用结果                                  │  │
│  │    ⣿ 最近 3 轮对话                                 │  │
│  │    ⣿ 当前编辑的文件                                │  │
│  │    🔒 用户最近一条消息 (不可拖动)                    │  │
│  │    🔒 系统提示 (不可拖动)                           │  │
│  └───────────────────────────────────────────────────┘  │
│                                                       │
└───────────────────────────────────────────────────────┘
```

**策略预设详情**：

| 预设 | 历史压缩 | 工具裁剪 | 去重 | 优先级淘汰 | 适用场景 |
|------|---------|---------|------|-----------|---------|
| 保守模式 | 保留 12 轮，只折叠 30 行以上代码块 | 只截断 300 行以上 | 仅精确重复 | 95% 才触发 | 上下文窗口大（200K+）、不太爆 |
| 均衡模式 | 保留 8 轮，折叠 10 行以上 | 150 行截断 | 精确 + 同文件 | 75/85/92% 三级 | 大多数用户（默认） |
| 激进模式 | 保留 4 轮，折叠 5 行以上 | 80 行截断 | 全部启用 | 60/75/85% 三级 | 上下文窗口小或经常爆 |

**关键交互**：

- 选择预设后，下方所有滑块/开关自动更新到预设值
- 选择"自定义"后可自由调整每个参数
- 修改任何参数后立刻自动保存（存到本地 JSON），下次启动保留
- 每个策略卡片底部显示"预估效果"，让用户看到调整后能省多少 token
- 所有修改实时生效，不需要重启

---

### 3.5 Tab 4: 历史记录

```
┌───────────────────────────────────────────────────────┐
│  历史记录                                              │
│                                                       │
│  ┌─ 总计 ──────────────────────────────────────────┐  │
│  │  累计处理: 142 个 session                        │  │
│  │  累计节省: 3,842,100 tokens (约 $57.6)           │  │
│  │  平均压缩率: 38%                                 │  │
│  └──────────────────────────────────────────────────┘  │
│                                                       │
│  ┌─ 趋势图 (最近 7 天) ────────────────────────────┐  │
│  │  📊 每日 token 消耗 vs 节省量 (柱状图)            │  │
│  └──────────────────────────────────────────────────┘  │
│                                                       │
│  ┌─ Session 列表 ──────────────────────────────────┐  │
│  │  时间           │ 模型        │ 原始    │ 节省   │  │
│  │  03-06 14:32   │ claude-opus │ 185K   │ 62K   │  │
│  │  03-06 11:15   │ gpt-4o     │ 112K   │ 38K   │  │
│  │  03-05 16:48   │ claude-opus │ 198K   │ 71K   │  │
│  │  ...                                           │  │
│  └──────────────────────────────────────────────────┘  │
│                                                       │
│  [清除所有历史]                                        │
└───────────────────────────────────────────────────────┘
```

---

### 3.6 设置弹窗（右上角齿轮图标）

只放**极少量全局设置**，不放压缩策略（策略在 Tab 3）：

```
┌─ 设置 ──────────────────────────┐
│                                 │
│  代理端口: [8090]               │
│  控制面板端口: [3000]            │
│  目标 API: [https://api.ant...] │
│                                 │
│  ☑ 启动时自动打开浏览器          │
│  ☑ 上下文超 75% 时浏览器通知     │
│  ☑ 检测到重复内容时提示          │
│                                 │
│  上下文窗口大小:                 │
│  ○ 自动识别 (从 model 字段推断)  │
│  ○ 手动设置: [200000] tokens    │
│                                 │
│  [保存]  [取消]                  │
└─────────────────────────────────┘
```

---

## 4. 压缩引擎（后端逻辑）

> 以下是 Web UI 背后的压缩引擎实现细节。用户不需要了解这些，只需在 Web 上点按钮。

### 4.1 对话历史滑动压缩

- 保留最近 N 轮完整对话（N 由 Web UI 滑块控制）
- 更早的对话按规则压缩：
  - user 消息：保留前 M 字符作为意图索引
  - assistant 消息中的代码块：替换为 `[代码块: {语言}, {行数}行, 涉及文件: {文件名}]`
  - assistant 消息中的纯文本：保留前 200 字符
  - 工具调用结果：替换为 `[工具调用: {工具名}, 返回 {字节数} 字节]`
- 包含保护关键词的消息不压缩（关键词列表由 Web UI 管理）

### 4.2 工具返回结果智能裁剪

**代码文件（tree-sitter AST 解析）**：

```
原始: 完整 500 行 Python 文件
裁剪后:
  # 文件: src/auth/handler.py (500行 → 120行)
  import flask
  from .models import User

  class AuthHandler:
      """处理用户认证的核心类"""
      def login(self, username: str, password: str) -> Token:
          """用户登录"""
          ...  # [函数体: 45行, 已折叠]
      def logout(self, token: str) -> bool:
          """用户登出"""
          self.cache.delete(token)
          return True
```

支持语言（tree-sitter）：Python、JavaScript/TypeScript、Go、Rust、Java、C/C++、Ruby、PHP。不支持的语言回退到行数截断。

**命令输出**：保留头部 N 行 + 尾部 N 行，中间替换为 `[... 省略 X 行 ...]`，错误输出完整保留。

**JSON**：保留结构（键名），值超过阈值的截断。

**日志**：只保留 ERROR/WARN + 尾部 N 行。

### 4.3 重复内容去重

```
Level 1: 精确重复 (hash 完全相同) → 替换为引用
Level 2: 同文件不同版本 (路径相同) → 只保留最新版本
Level 3: 相似内容 (相似度>90%) → 保留最新 + 差异摘要
```

### 4.4 优先级淘汰

当上下文超过阈值时，按优先级从低到高淘汰（淘汰顺序由 Web UI 拖拽排序决定）。默认淘汰顺序：早期对话 → MCP schema → 工具结果 → 近期对话 → 当前文件。系统提示和用户最新消息永远不淘汰。

---

## 5. 数据存储

### 5.1 存储方式

所有数据以 JSON 文件存储在项目 `data/` 目录下，不使用任何数据库。

```
contextpilot/
└── data/
    ├── settings.json          # 全局设置（端口、通知开关等）
    ├── strategies.json        # 压缩策略配置（Web UI 中的所有选项）
    ├── sessions/
    │   ├── 2026-03-06_143200.json   # 每个 session 一个文件
    │   ├── 2026-03-06_111500.json
    │   └── ...
    └── presets/
        ├── conservative.json  # 保守模式预设
        ├── balanced.json      # 均衡模式预设（默认）
        └── aggressive.json    # 激进模式预设
```

### 5.2 settings.json 结构

```json
{
  "proxy_port": 8090,
  "dashboard_port": 3000,
  "target_url": "https://api.anthropic.com",
  "auto_open_browser": true,
  "notifications": {
    "context_warn": true,
    "duplicate_detected": true
  },
  "context_window": {
    "mode": "auto",
    "manual_size": 200000
  }
}
```

### 5.3 strategies.json 结构

```json
{
  "active_preset": "balanced",
  "history_compression": {
    "enabled": true,
    "keep_recent_turns": 8,
    "summary_max_chars": 150,
    "code_block_threshold": 10,
    "preserve_keywords": ["error", "bug", "fix", "important", "decision", "architecture"]
  },
  "tool_result_trimming": {
    "enabled": true,
    "code_file": {
      "max_lines": 150,
      "fold_function_body_threshold": 20,
      "keep_signatures": true,
      "keep_imports": true,
      "keep_docstrings": true
    },
    "command_output": {
      "max_lines": 100,
      "head_lines": 30,
      "tail_lines": 30,
      "keep_errors": true
    },
    "json": { "max_value_length": 100 },
    "log": { "keep_levels": ["ERROR", "WARN"], "tail_lines": 20 }
  },
  "dedup": {
    "enabled": true,
    "exact_match": true,
    "same_file": true,
    "similar_content": false,
    "similarity_threshold": 0.9
  },
  "priority_eviction": {
    "enabled": true,
    "thresholds": { "level1": 0.75, "level2": 0.85, "level3": 0.92 },
    "eviction_order": [
      "early_history",
      "mcp_schema",
      "tool_results",
      "recent_history",
      "current_files"
    ]
  }
}
```

### 5.4 Session 文件结构

```json
{
  "id": "2026-03-06_143200",
  "start_time": "2026-03-06T14:32:00",
  "end_time": "2026-03-06T16:15:00",
  "model": "claude-opus-4",
  "api_type": "anthropic",
  "total_requests": 47,
  "tokens": {
    "original": 185000,
    "compressed": 123000,
    "saved": 62000
  },
  "compression_log": [
    {
      "time": "2026-03-06T14:45:12",
      "action": "history_compress",
      "tokens_before": 89400,
      "tokens_after": 61200,
      "tokens_saved": 28200
    },
    {
      "time": "2026-03-06T15:02:33",
      "action": "dedup",
      "detail": "routes.py read 3 times, kept latest",
      "tokens_saved": 18000
    }
  ]
}
```

### 5.5 隐私保证

JSON 文件中**不存储任何代码内容或对话内容**，只存储统计数字和操作日志。用户可以随时删除 `data/` 目录清除所有本地数据。

---

## 6. 系统架构

### 6.1 代理核心流程

```
[AI 工具] ─── HTTP POST ──▶ [ContextPilot Proxy :8090]
  (header 含 API key,                │
   body 含 messages)          ┌──────┴──────┐
                              │  路径识别    │ /v1/messages → Anthropic
                              │             │ /v1/chat/completions → OpenAI
                              │             │ 其他 → 直接透传
                              └──────┬──────┘
                                     │
                              ┌──────┴──────┐
                              │  解析 body   │ 提取 messages 数组
                              │  (不碰header)│
                              └──────┬──────┘
                                     │
                              ┌──────┴──────┐
                              │  Token 分析  │ 计算各部分占用
                              └──────┬──────┘
                                     │
                              ┌──────┴──────┐
                              │  读取策略    │ 从 strategies.json
                              │  (内存缓存)  │ (Web UI 修改时热更新)
                              └──────┬──────┘
                                     │
                              ┌──────┴──────┐
                              │  压缩执行    │ 按已启用策略执行
                              └──────┬──────┘
                                     │
                              ┌──────┴──────┐
                              │  原样转发    │ header 不动, body 替换
                              └──────┬──────┘
                                     │
[AI 工具] ◀── HTTP Response (直接透传) ──┘
```

### 6.2 前后端通信

```
Vue 控制面板 (localhost:3000)
  │
  ├── WebSocket ← 后端实时推送: token 数据、告警、压缩事件
  │
  ├── REST API → 读写策略:
  │     GET  /api/strategies        → 获取当前策略配置
  │     PUT  /api/strategies        → 更新策略 (Web UI 修改时调用)
  │     POST /api/compress-now      → 手动触发压缩
  │     POST /api/new-session       → 开新 session
  │
  ├── REST API → 消息管理:
  │     GET  /api/messages          → 获取当前上下文消息列表
  │     POST /api/messages/:id/trim → 裁剪指定消息
  │     POST /api/messages/:id/protect → 标记保护
  │     DELETE /api/messages/:id    → 删除指定消息
  │     POST /api/messages/batch-dedup → 批量去重
  │
  ├── REST API → 设置:
  │     GET  /api/settings          → 获取全局设置
  │     PUT  /api/settings          → 更新设置
  │
  └── REST API → 历史:
        GET  /api/sessions          → 获取 session 列表
        GET  /api/sessions/:id      → 获取单个 session 详情
        DELETE /api/sessions        → 清除所有历史
```

### 6.3 项目目录结构

```
contextpilot/
├── start.sh                     # macOS/Linux 一键启动脚本
├── start.bat                    # Windows 一键启动脚本
├── requirements.txt             # Python 依赖
├── backend/
│   ├── main.py                  # FastAPI 入口
│   ├── proxy/
│   │   ├── server.py            # 反向代理核心
│   │   ├── router.py            # 路径识别 (Anthropic / OpenAI)
│   │   └── forwarder.py         # httpx 异步转发 (header 透传)
│   ├── analyzer/
│   │   ├── token_counter.py     # token 计数 (tiktoken)
│   │   ├── context_parser.py    # 解析 messages，分类各部分
│   │   └── detector.py          # 检测重复、异常大块
│   ├── compressor/
│   │   ├── engine.py            # 压缩决策引擎
│   │   ├── history.py           # 对话历史滑动压缩
│   │   ├── tool_results.py      # 工具返回结果裁剪
│   │   ├── dedup.py             # 重复内容去重
│   │   ├── code_trimmer.py      # tree-sitter AST 代码裁剪
│   │   └── priority.py          # 优先级评分与淘汰
│   ├── api/
│   │   ├── strategies.py        # 策略 CRUD API
│   │   ├── messages.py          # 消息管理 API
│   │   ├── settings.py          # 设置 API
│   │   └── sessions.py          # 历史记录 API
│   ├── storage/
│   │   └── json_store.py        # JSON 文件读写封装
│   ├── ws/
│   │   └── broadcaster.py       # WebSocket 实时推送
│   └── models.py                # 智能模型识别 (model → context size)
├── frontend/
│   ├── src/
│   │   ├── App.vue
│   │   ├── views/
│   │   │   ├── Overview.vue     # Tab 1: 概览
│   │   │   ├── Messages.vue     # Tab 2: 消息管理
│   │   │   ├── Strategies.vue   # Tab 3: 压缩策略
│   │   │   └── History.vue      # Tab 4: 历史记录
│   │   ├── components/
│   │   │   ├── ContextGauge.vue # 上下文容量仪表
│   │   │   ├── TokenBreakdown.vue # 分类占比图
│   │   │   ├── MessageRow.vue   # 消息行 (含操作菜单)
│   │   │   ├── StrategyCard.vue # 策略卡片 (含滑块开关)
│   │   │   ├── PresetSelector.vue # 预设选择器
│   │   │   ├── AlertBanner.vue  # 实时告警
│   │   │   ├── SettingsModal.vue # 设置弹窗
│   │   │   └── SessionList.vue  # Session 历史列表
│   │   ├── composables/
│   │   │   ├── useWebSocket.js  # WebSocket 连接
│   │   │   └── useApi.js        # REST API 调用封装
│   │   └── stores/
│   │       ├── context.js       # 上下文实时状态
│   │       └── strategies.js    # 策略配置状态
│   ├── package.json
│   └── vite.config.js
├── data/                        # 运行时数据 (JSON 文件, gitignore)
│   ├── settings.json
│   ├── strategies.json
│   ├── sessions/
│   └── presets/
├── .gitignore                   # data/sessions/ 等运行时数据
└── README.md
```

---

## 7. API 兼容性

### 7.1 自动识别

| 请求路径 | 识别为 | 适用工具 |
|---------|--------|---------|
| `/v1/messages` | Anthropic 格式 | Claude Code, 部分 Cursor |
| `/v1/chat/completions` | OpenAI 格式 | Cursor, Copilot, OpenCode, Codex |
| 其他路径 | 未知格式 | 直接透传不压缩，保证不出错 |

### 7.2 Streaming 支持

- 请求压缩：在转发前完成
- 响应透传：SSE/streaming 响应原样逐块转发，不做任何处理

### 7.3 智能模型识别

从请求 body 的 `model` 字段自动推断上下文窗口大小：

```python
MODEL_CONTEXT_SIZES = {
    "claude-opus-4":      200_000,
    "claude-sonnet-4":    200_000,
    "gpt-4o":             128_000,
    "gpt-5.3":            272_000,
    "deepseek-chat":      128_000,
    # 未识别的模型默认 128,000
}
```

---

## 8. 安全与隐私

| 数据类型 | 处理方式 |
|---------|---------|
| API key | **从不读取**，原样透传 |
| 请求 body | **仅在内存中短暂处理**，不写入文件 |
| 统计数据 | JSON 文件存储，**不含任何代码或对话内容** |
| 所有数据 | 纯本地，不发送到任何远端服务器 |

---

## 9. 开发计划

### Phase 1: MVP

- 反向代理核心（FastAPI + httpx，header 透传）
- 路径自动识别（Anthropic / OpenAI）+ Streaming 透传
- 基础 token 计数（tiktoken）+ 模型自动识别
- 对话历史滑动压缩 + 工具结果按行数截断 + hash 去重
- JSON 文件存储
- Web 控制面板：概览页 + 策略页（含三个预设）
- `start.sh` / `start.bat` 一键启动

### Phase 2: 完整功能

- tree-sitter AST 代码裁剪（Python, JS/TS, Go）
- 优先级淘汰（拖拽排序）
- 消息管理页（单条裁剪、保护、删除、批量操作）
- 命令输出 / JSON / 日志智能裁剪
- 历史记录页 + 趋势图
- 浏览器 Notification 告警
- 策略参数实时预估效果

### Phase 3: 生态

- 更多 tree-sitter 语言支持
- MCP tool schema 裁剪
- 社区贡献自定义策略插件
- Docker 镜像
- 自定义预设导入/导出

---

## 10. 成功指标

| 指标 | 目标 |
|------|------|
| 上下文压缩率 | 典型 session 减少 30-50% token |
| 延迟 | 代理额外延迟 < 50ms |
| 信息保留 | 不丢失影响编码质量的关键上下文 |
| 启动体验 | `git clone` + `./start.sh` 3 分钟可用 |
| GitHub Stars | 3 个月内 1,000+ |

---

## 11. 非目标

- **不做认证** — 没有账号、登录、注册、付费
- **不碰 API key** — 完全由 AI 工具自己管理
- **不存代码内容** — 代码只在内存中短暂存在
- **不修改 AI 回复** — 只优化发给 AI 的上下文
- **不做云服务** — 没有服务器、没有 SaaS
- **不用数据库** — JSON 文件即全部存储
- **不发布到 PyPI** — git clone 下来直接用

---

## 12. 竞品分析

| 方案 | 局限 |
|------|------|
| 各工具自带 auto-compact | 黑盒、不可控、丢失关键上下文 |
| Ralph Orchestrator | 重启 session 绕过问题，不是解决 |
| 手动开新 session | 打断工作流，丢失所有上下文 |
| **ContextPilot** | **可视化操作、策略可选、实时监控、本地运行** |

---

## 13. 风险与对策

| 风险 | 对策 |
|------|------|
| 压缩过度 | 默认均衡预设 + 用户可在 Web UI 实时调整 + 保护机制 |
| API 格式变更 | 未识别路径直接透传不压缩 |
| 延迟影响体验 | 异步处理，目标 <50ms |
| 语言不支持 | 回退到行数截断 |
| 用户误删消息 | 删除操作有确认弹窗 + 下次请求才生效可挽回 |

---

*文档版本: v2.0*
*最后更新: 2026-03-06*
