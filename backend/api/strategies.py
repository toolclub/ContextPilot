# 压缩策略 API 路由

from fastapi import APIRouter
from fastapi.responses import JSONResponse
from backend.storage import json_store

router = APIRouter()


@router.get("/strategies")
async def get_strategies():
    """获取当前压缩策略配置"""
    data = json_store.get_strategies()
    return JSONResponse(content=data)


@router.put("/strategies")
async def update_strategies(body: dict):
    """更新压缩策略配置，立即生效"""
    json_store.save_strategies(body)
    return JSONResponse(content={"ok": True, "message": "策略已更新"})


@router.get("/strategies/presets")
async def list_presets():
    """返回所有可用预设列表"""
    presets = json_store.list_presets()
    return JSONResponse(content={"presets": presets})


@router.post("/strategies/preset/{name}")
async def apply_preset(name: str):
    """应用指定预设"""
    preset = json_store.get_preset(name)
    if preset is None:
        return JSONResponse(status_code=404, content={"error": f"预设 '{name}' 不存在"})
    json_store.save_strategies(preset)
    return JSONResponse(content={"ok": True, "message": f"已应用预设: {name}", "strategies": preset})
