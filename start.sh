#!/bin/bash
# ContextPilot 一键启动脚本（macOS/Linux）
# 自动检查环境、安装依赖、构建前端、启动服务

set -e

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$SCRIPT_DIR"

# 检查 Python 版本
echo "检查 Python 版本..."
PYTHON_CMD=""
for cmd in python3.11 python3.12 python3.13 python3 python; do
    if command -v "$cmd" &>/dev/null; then
        VERSION=$("$cmd" -c "import sys; print(f'{sys.version_info.major}.{sys.version_info.minor}')" 2>/dev/null)
        MAJOR=$(echo "$VERSION" | cut -d. -f1)
        MINOR=$(echo "$VERSION" | cut -d. -f2)
        if [ "$MAJOR" -ge 3 ] && [ "$MINOR" -ge 11 ]; then
            PYTHON_CMD="$cmd"
            echo "  使用 Python $VERSION ($cmd)"
            break
        fi
    fi
done

if [ -z "$PYTHON_CMD" ]; then
    echo "错误：需要 Python 3.11+，请先安装"
    exit 1
fi

# 创建虚拟环境（如不存在）
if [ ! -d ".venv" ]; then
    echo "创建虚拟环境..."
    "$PYTHON_CMD" -m venv .venv
fi

# 激活虚拟环境
source .venv/bin/activate

# 安装 Python 依赖
echo "安装 Python 依赖..."
pip install -q -r requirements.txt

# 检查 Node.js 并构建前端
if command -v node &>/dev/null; then
    if [ ! -d "dist" ] || [ ! -f "dist/index.html" ]; then
        echo "构建前端..."
        cd frontend
        if [ ! -d "node_modules" ]; then
            npm install
        fi
        npm run build
        cd ..
    fi
else
    echo "提示：未找到 Node.js，跳过前端构建（仅后端代理功能可用）"
fi

# 启动服务
echo "启动 ContextPilot..."
python -m backend.main "$@"
