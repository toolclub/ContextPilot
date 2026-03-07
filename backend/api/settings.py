# 全局设置 API 路由

from fastapi import APIRouter
from fastapi.responses import JSONResponse
from backend.storage import json_store

router = APIRouter()


@router.get("/settings")
async def get_settings():
    """获取全局设置"""
    data = json_store.get_settings()
    return JSONResponse(content=data)


@router.put("/settings")
async def update_settings(body: dict):
    """更新全局设置"""
    json_store.save_settings(body)
    return JSONResponse(content={"ok": True, "message": "设置已保存"})
