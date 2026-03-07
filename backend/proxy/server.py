# 代理核心处理器，拦截并优化 LLM API 请求

import json
import time
import copy
import asyncio
from datetime import datetime
from fastapi import Request
from fastapi.responses import Response

from backend.proxy.router import detect_api_type
from backend.proxy.forwarder import forward_request
from backend.analyzer.token_counter import count_messages_tokens, count_tokens
from backend.analyzer.context_parser import parse_context
from backend.compressor.engine import compress
from backend.compressor.dedup import dedup_messages
from backend.models import get_context_size
from backend.storage import json_store
from backend.ws.broadcaster import broadcaster

# 全局代理状态（内存中维护）
_state = {
    "target_url": "https://api.anthropic.com",
    "current_session_id": None,
    "messages": [],          # 当前上下文消息列表（带元数据）
    "message_meta": [],      # 消息元数据列表（供 API 读取）
    "context_stats": {},     # 上下文统计信息
    "context_size": 128_000, # 当前推断的上下文窗口大小
    "session_stats": {       # 当前 session 的统计数据
        "total_requests": 0,
        "total_saved_tokens": 0,
        "original_tokens": 0,
        "compressed_tokens": 0,
        "model": "unknown",
        "start_time": None
    }
}


def init_state(target_url: str):
    """初始化代理状态"""
    _state["target_url"] = target_url
    _state["current_session_id"] = _generate_session_id()
    _state["session_stats"]["start_time"] = datetime.now().isoformat()


def _generate_session_id() -> str:
    """生成 session ID（时间戳格式）"""
    return datetime.now().strftime("%Y%m%d_%H%M%S")


def get_state() -> dict:
    """获取当前代理状态（供 API 端点读取）"""
    return _state


def set_message_protected(msg_id: int, protected: bool) -> bool:
    """设置消息保护状态"""
    for meta in _state["message_meta"]:
        if meta.get("id") == msg_id:
            meta["protected"] = protected
            return True
    return False


def delete_message(msg_id: int) -> bool:
    """删除指定消息"""
    meta_list = _state["message_meta"]
    for i, meta in enumerate(meta_list):
        if meta.get("id") == msg_id:
            # 同步删除消息列表中对应的消息
            orig_idx = meta.get("original_index", -1)
            if 0 <= orig_idx < len(_state["messages"]):
                _state["messages"].pop(orig_idx)
                # 更新后续消息的 original_index
                for m in meta_list:
                    if m.get("original_index", -1) > orig_idx:
                        m["original_index"] -= 1
            meta_list.pop(i)
            return True
    return False


def batch_dedup() -> int:
    """批量去重当前上下文"""
    config = json_store.get_strategies().get("dedup", {"enabled": True, "exact_match": True, "same_file": True})
    messages = _state["messages"]
    deduped, saved = dedup_messages(messages, config)
    _state["messages"] = deduped
    _update_message_meta(deduped)
    return saved


def compress_now() -> dict:
    """立即对当前上下文执行压缩"""
    messages = _state["messages"]
    if not messages:
        return {"saved_tokens": 0, "actions": []}

    compressed, stats = compress(messages, _state["context_size"])
    _state["messages"] = compressed
    _update_message_meta(compressed)

    # 更新 session 统计
    _state["session_stats"]["total_saved_tokens"] += stats.get("saved_tokens", 0)

    # 广播压缩事件
    asyncio.create_task(broadcaster.broadcast_compress_event(stats))

    return stats


def new_session() -> str:
    """开启新 session，保存当前 session 统计，清空上下文"""
    # 保存当前 session 统计
    _save_current_session()

    # 清空状态
    session_id = _generate_session_id()
    _state["current_session_id"] = session_id
    _state["messages"] = []
    _state["message_meta"] = []
    _state["context_stats"] = {}
    _state["session_stats"] = {
        "total_requests": 0,
        "total_saved_tokens": 0,
        "original_tokens": 0,
        "compressed_tokens": 0,
        "model": "unknown",
        "start_time": datetime.now().isoformat()
    }

    return session_id


def _save_current_session():
    """保存当前 session 统计到文件"""
    session_id = _state["current_session_id"]
    if not session_id:
        return

    stats = _state["session_stats"]
    original = stats.get("original_tokens", 0)
    compressed = stats.get("compressed_tokens", 0)
    saved = stats.get("total_saved_tokens", 0)

    session_data = {
        "id": session_id,
        "start_time": stats.get("start_time"),
        "end_time": datetime.now().isoformat(),
        "model": stats.get("model", "unknown"),
        "total_requests": stats.get("total_requests", 0),
        "original_tokens": original,
        "compressed_tokens": compressed,
        "saved_tokens": saved,
        "compression_ratio": round(saved / original, 3) if original > 0 else 0
    }

    json_store.save_session(session_id, session_data)


def _update_message_meta(messages: list):
    """更新消息元数据列表（供 API 端点读取）"""
    meta_list = []
    for i, msg in enumerate(messages):
        if not isinstance(msg, dict):
            continue

        role = msg.get("role", "unknown")
        content = msg.get("content", "")
        if isinstance(content, list):
            text = str(content)
        else:
            text = str(content)

        # 计算 token 数
        tokens = count_tokens(text)
        # 内容预览
        preview = text[:80].replace("\n", " ") + ("..." if len(text) > 80 else "")

        # 查找是否有保护标记（从旧元数据中继承）
        protected = False
        old_meta = _state["message_meta"]
        if i < len(old_meta):
            protected = old_meta[i].get("protected", False)

        meta_list.append({
            "id": i,
            "original_index": i,
            "role": role,
            "tokens": tokens,
            "preview": preview,
            "protected": protected,
            "is_tool": role == "tool" or (
                role == "user" and isinstance(content, list) and
                any(isinstance(b, dict) and b.get("type") == "tool_result" for b in content)
            )
        })

    _state["message_meta"] = meta_list


def _extract_messages(body: dict, api_type: str) -> list:
    """从请求体中提取 messages 数组"""
    return body.get("messages", [])


def _extract_system(body: dict, api_type: str) -> str:
    """从请求体中提取系统提示"""
    if api_type == "anthropic":
        system = body.get("system", "")
        if isinstance(system, list):
            # Anthropic 格式：system 可能是内容块列表
            return " ".join(
                b.get("text", "") for b in system
                if isinstance(b, dict)
            )
        return system or ""
    else:
        # OpenAI 格式：system 在 messages 数组中
        for msg in body.get("messages", []):
            if isinstance(msg, dict) and msg.get("role") == "system":
                return msg.get("content", "")
        return ""


async def handle_request(request: Request, path: str) -> Response:
    """
    处理代理请求的核心函数

    1. 读取 body，解析 JSON
    2. 识别 API 类型
    3. 如果有 messages，压缩后替换
    4. 转发到目标 URL
    5. 更新状态并广播
    """
    target_url = _state["target_url"]

    # 构建目标 URL（保留 query string）
    query_string = request.url.query
    full_target = f"{target_url}/{path}"
    if query_string:
        full_target += f"?{query_string}"

    # 读取原始 body
    raw_body = await request.body()

    # 尝试解析 JSON
    try:
        body = json.loads(raw_body)
    except (json.JSONDecodeError, Exception):
        # 无法解析 JSON，直接转发
        return await forward_request(request, full_target, raw_body)

    # 识别 API 类型
    api_type = detect_api_type(path)

    # 非已知 API 类型，直接转发
    if api_type == "unknown" or "messages" not in body:
        return await forward_request(request, full_target, raw_body)

    # 提取 messages 和 system
    messages = _extract_messages(body, api_type)
    system = _extract_system(body, api_type)
    model = body.get("model", "unknown")

    # 推断上下文窗口大小
    context_size = get_context_size(model)
    _state["context_size"] = context_size
    _state["session_stats"]["model"] = model

    # 计算原始 token 数
    original_tokens = count_messages_tokens(messages)
    if system:
        original_tokens += count_tokens(system)

    # 执行压缩
    compressed_messages, compress_stats = compress(messages, context_size)

    # 计算压缩后 token 数
    final_tokens = count_messages_tokens(compressed_messages)
    if system:
        final_tokens += count_tokens(system)

    # 更新 session 统计
    _state["session_stats"]["total_requests"] += 1
    _state["session_stats"]["original_tokens"] += original_tokens
    _state["session_stats"]["compressed_tokens"] += final_tokens
    saved = compress_stats.get("saved_tokens", 0)
    _state["session_stats"]["total_saved_tokens"] += saved

    # 更新当前上下文状态
    _state["messages"] = copy.deepcopy(compressed_messages)
    _update_message_meta(compressed_messages)

    # 解析上下文分布
    context_info = parse_context(compressed_messages, system)
    usage_ratio = final_tokens / context_size if context_size > 0 else 0

    _state["context_stats"] = {
        "total_tokens": final_tokens,
        "context_size": context_size,
        "percentage": round(usage_ratio * 100, 1),
        "breakdown": context_info.get("breakdown", {}),
        "session_saved_tokens": _state["session_stats"]["total_saved_tokens"],
        "session_original_tokens": _state["session_stats"]["original_tokens"]
    }

    # 通过 WebSocket 广播更新
    await broadcaster.broadcast_context_update(_state["context_stats"])

    # 如果有压缩操作，广播压缩事件
    if saved > 0:
        await broadcaster.broadcast_compress_event(compress_stats)

    # 如果上下文超过 75%，发送告警
    settings = json_store.get_settings()
    if usage_ratio >= 0.75 and settings.get("notifications", {}).get("context_warn", True):
        await broadcaster.broadcast_alert(
            "context_warn",
            f"上下文已使用 {round(usage_ratio * 100, 1)}%，请考虑开启新 session"
        )

    # 将压缩后的 messages 写回 body
    modified_body = copy.deepcopy(body)
    modified_body["messages"] = compressed_messages
    modified_body_bytes = json.dumps(modified_body, ensure_ascii=False).encode("utf-8")

    # 转发修改后的请求
    return await forward_request(request, full_target, modified_body_bytes)
