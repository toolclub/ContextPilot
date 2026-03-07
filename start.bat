@echo off
:: ContextPilot 一键启动脚本（Windows）
:: 自动检查环境、安装依赖、构建前端、启动服务

setlocal enabledelayedexpansion

cd /d "%~dp0"

:: 检查 Python 版本
echo 检查 Python 版本...
set PYTHON_CMD=
for %%P in (python python3) do (
    where %%P >nul 2>&1
    if !errorlevel! == 0 (
        for /f "tokens=*" %%V in ('%%P -c "import sys; print(f'{sys.version_info.major}.{sys.version_info.minor}')" 2^>nul') do (
            for /f "tokens=1,2 delims=." %%A in ("%%V") do (
                if %%A GEQ 3 if %%B GEQ 11 (
                    set PYTHON_CMD=%%P
                    echo   使用 Python %%V
                )
            )
        )
    )
)

if "%PYTHON_CMD%"=="" (
    echo 错误：需要 Python 3.11+，请先安装
    pause
    exit /b 1
)

:: 创建虚拟环境（如不存在）
if not exist ".venv" (
    echo 创建虚拟环境...
    %PYTHON_CMD% -m venv .venv
)

:: 激活虚拟环境
call .venv\Scripts\activate.bat

:: 安装 Python 依赖
echo 安装 Python 依赖...
pip install -q -r requirements.txt

:: 检查 Node.js 并构建前端
where node >nul 2>&1
if %errorlevel% == 0 (
    if not exist "dist\index.html" (
        echo 构建前端...
        cd frontend
        if not exist "node_modules" (
            npm install
        )
        npm run build
        cd ..
    )
) else (
    echo 提示：未找到 Node.js，跳过前端构建（仅后端代理功能可用）
)

:: 启动服务
echo 启动 ContextPilot...
python -m backend.main %*
