# WebSocket 广播器，向所有已连接客户端推送消息

import json
import asyncio
from typing import List
from fastapi import WebSocket


class Broadcaster:
    """WebSocket 广播器，维护所有已连接的客户端"""

    def __init__(self):
        # 已连接的 WebSocket 客户端列表
        self._clients: List[WebSocket] = []

    async def connect(self, websocket: WebSocket):
        """接受并记录新的 WebSocket 连接"""
        await websocket.accept()
        self._clients.append(websocket)

    def disconnect(self, websocket: WebSocket):
        """移除断开连接的客户端"""
        if websocket in self._clients:
            self._clients.remove(websocket)

    async def broadcast(self, data: dict):
        """向所有已连接的客户端广播 JSON 消息"""
        if not self._clients:
            return
        message = json.dumps(data, ensure_ascii=False)
        # 收集需要移除的断开连接
        disconnected = []
        for client in self._clients:
            try:
                await client.send_text(message)
            except Exception:
                # 连接已断开，标记待移除
                disconnected.append(client)
        # 移除已断开的连接
        for client in disconnected:
            self.disconnect(client)

    async def broadcast_context_update(self, stats: dict):
        """广播上下文状态更新"""
        await self.broadcast({
            "type": "context_update",
            "data": stats
        })

    async def broadcast_compress_event(self, event: dict):
        """广播压缩事件"""
        await self.broadcast({
            "type": "compress_event",
            "data": event
        })

    async def broadcast_alert(self, alert_type: str, message: str):
        """广播告警消息"""
        await self.broadcast({
            "type": "alert",
            "data": {
                "alert_type": alert_type,
                "message": message
            }
        })


# 全局单例广播器
broadcaster = Broadcaster()
