# 消息管理 API 路由

from fastapi import APIRouter
from fastapi.responses import JSONResponse
from backend.proxy import server as proxy_server
from backend.compressor import engine as compress_engine

router = APIRouter()


@router.get("/messages")
async def get_messages():
    """返回当前上下文消息列表"""
    state = proxy_server.get_state()
    return JSONResponse(content={
        "messages": state.get("message_meta", []),
        "total": len(state.get("message_meta", []))
    })


@router.get("/context")
async def get_context():
    """返回当前上下文统计信息"""
    state = proxy_server.get_state()
    return JSONResponse(content=state.get("context_stats", {}))


@router.post("/messages/{msg_id}/protect")
async def protect_message(msg_id: int):
    """标记消息为保护状态（不会被压缩）"""
    ok = proxy_server.set_message_protected(msg_id, True)
    if not ok:
        return JSONResponse(status_code=404, content={"error": "消息不存在"})
    return JSONResponse(content={"ok": True})


@router.post("/messages/{msg_id}/unprotect")
async def unprotect_message(msg_id: int):
    """取消消息保护状态"""
    ok = proxy_server.set_message_protected(msg_id, False)
    if not ok:
        return JSONResponse(status_code=404, content={"error": "消息不存在"})
    return JSONResponse(content={"ok": True})


@router.delete("/messages/{msg_id}")
async def delete_message(msg_id: int):
    """删除指定消息"""
    ok = proxy_server.delete_message(msg_id)
    if not ok:
        return JSONResponse(status_code=404, content={"error": "消息不存在"})
    return JSONResponse(content={"ok": True})


@router.post("/messages/batch-dedup")
async def batch_dedup():
    """批量去重当前上下文中的重复消息"""
    saved = proxy_server.batch_dedup()
    return JSONResponse(content={"ok": True, "saved_tokens": saved})


@router.post("/compress-now")
async def compress_now():
    """立即对当前上下文执行压缩"""
    result = proxy_server.compress_now()
    return JSONResponse(content=result)


@router.post("/new-session")
async def new_session():
    """开启新 session，清空当前上下文"""
    session_id = proxy_server.new_session()
    return JSONResponse(content={"ok": True, "session_id": session_id})
