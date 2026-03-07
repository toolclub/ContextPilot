# ContextPilot 后端入口，FastAPI 应用

import argparse
import asyncio
import sys
import webbrowser
from contextlib import asynccontextmanager
from pathlib import Path

import uvicorn
from fastapi import FastAPI, WebSocket, WebSocketDisconnect, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles

from backend.ws.broadcaster import broadcaster
from backend.proxy import server as proxy_server
from backend.proxy.forwarder import close_client
from backend.storage import json_store
from backend.api.strategies import router as strategies_router
from backend.api.messages import router as messages_router
from backend.api.settings import router as settings_router
from backend.api.sessions import router as sessions_router


def parse_args():
    """解析命令行参数"""
    parser = argparse.ArgumentParser(
        description="ContextPilot - LLM API 透明代理，自动压缩上下文"
    )
    parser.add_argument(
        "--target",
        required=True,
        help="目标 API 地址（例如：https://api.anthropic.com）"
    )
    parser.add_argument(
        "--port",
        type=int,
        default=8090,
        help="代理端口（默认：8090）"
    )
    parser.add_argument(
        "--dashboard-port",
        type=int,
        default=3000,
        help="前端控制面板端口（默认：3000）"
    )
    parser.add_argument(
        "--no-browser",
        action="store_true",
        help="启动后不自动打开浏览器"
    )
    return parser.parse_args()


# 解析命令行参数（模块加载时执行）
_args = parse_args()


@asynccontextmanager
async def lifespan(app: FastAPI):
    """应用生命周期管理：初始化和清理"""
    # 初始化代理状态
    proxy_server.init_state(_args.target)

    # 确保 data 目录存在
    data_dir = Path(__file__).parent.parent / "data"
    data_dir.mkdir(exist_ok=True)
    (data_dir / "sessions").mkdir(exist_ok=True)

    # 加载设置（不存在则创建默认值）
    settings = json_store.get_settings()

    # 初始化策略（不存在则使用均衡预设）
    json_store.get_strategies()

    # 打印欢迎信息
    _print_welcome(_args)

    # 如果未设置 --no-browser，自动打开浏览器
    if not _args.no_browser:
        asyncio.get_event_loop().call_later(
            1.5,
            lambda: webbrowser.open(f"http://localhost:{_args.dashboard_port}")
        )

    yield

    # 清理：关闭 HTTP 客户端
    await close_client()


def _print_welcome(args):
    """打印欢迎信息"""
    print("\n" + "=" * 60)
    print("  ContextPilot - LLM API 上下文压缩代理")
    print("=" * 60)
    print(f"  代理端口:     http://localhost:{args.port}")
    print(f"  控制面板:     http://localhost:{args.dashboard_port}")
    print(f"  目标 API:     {args.target}")
    print("=" * 60)
    print("  使用方法：将 AI 工具的 API 地址改为：")
    print(f"    http://localhost:{args.port}")
    print("=" * 60)
    print("  按 Ctrl+C 停止服务\n")


# 创建 FastAPI 应用
app = FastAPI(
    title="ContextPilot",
    description="LLM API 透明代理，自动压缩上下文",
    version="0.1.0",
    lifespan=lifespan
)

# 允许所有来源的 CORS（控制面板在不同端口）
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# 挂载 API 路由
app.include_router(strategies_router, prefix="/api")
app.include_router(messages_router, prefix="/api")
app.include_router(settings_router, prefix="/api")
app.include_router(sessions_router, prefix="/api")


@app.websocket("/ws")
async def websocket_endpoint(websocket: WebSocket):
    """WebSocket 端点，实时推送状态到前端"""
    await broadcaster.connect(websocket)
    try:
        while True:
            # 保持连接，客户端可以发 ping
            await websocket.receive_text()
    except WebSocketDisconnect:
        broadcaster.disconnect(websocket)
    except Exception:
        broadcaster.disconnect(websocket)


# 尝试挂载前端静态文件
_dist_dir = Path(__file__).parent.parent / "dist"
if _dist_dir.exists() and (_dist_dir / "index.html").exists():
    app.mount("/assets", StaticFiles(directory=str(_dist_dir / "assets")), name="assets")

    @app.get("/")
    async def serve_index():
        """返回前端主页"""
        from fastapi.responses import FileResponse
        return FileResponse(str(_dist_dir / "index.html"))


@app.api_route("/{path:path}", methods=["GET", "POST", "PUT", "DELETE", "OPTIONS", "HEAD", "PATCH"])
async def proxy_handler(request: Request, path: str):
    """
    通配代理路由：处理所有未匹配 /api/* 的请求

    将请求转发到目标 API，并进行上下文压缩
    """
    return await proxy_server.handle_request(request, path)


if __name__ == "__main__":
    uvicorn.run(
        "backend.main:app",
        host="0.0.0.0",
        port=_args.port,
        log_level="info"
    )
