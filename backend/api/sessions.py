# Session 管理 API 路由

from fastapi import APIRouter
from fastapi.responses import JSONResponse
from backend.storage import json_store

router = APIRouter()


@router.get("/sessions")
async def list_sessions():
    """返回所有 session 列表"""
    sessions = json_store.list_sessions()
    return JSONResponse(content={"sessions": sessions, "total": len(sessions)})


@router.get("/sessions/{session_id}")
async def get_session(session_id: str):
    """获取单个 session 详情"""
    data = json_store.get_session(session_id)
    if data is None:
        return JSONResponse(status_code=404, content={"error": "Session 不存在"})
    return JSONResponse(content=data)


@router.delete("/sessions")
async def clear_sessions():
    """清除所有 session 历史"""
    json_store.clear_sessions()
    return JSONResponse(content={"ok": True, "message": "所有 session 历史已清除"})
