# 上下文解析器，分析 messages 数组各部分的 token 占用

from .token_counter import count_tokens, count_messages_tokens


def _get_message_text(msg: dict) -> str:
    """提取消息的文本内容"""
    content = msg.get("content", "")
    if isinstance(content, str):
        return content
    elif isinstance(content, list):
        parts = []
        for block in content:
            if isinstance(block, dict):
                text = block.get("text", "") or block.get("content", "")
                if isinstance(text, str):
                    parts.append(text)
                elif isinstance(text, list):
                    for sub in text:
                        if isinstance(sub, dict):
                            parts.append(str(sub.get("text", "")))
        return "\n".join(parts)
    return str(content)


def _is_tool_message(msg: dict) -> bool:
    """判断消息是否为工具调用结果"""
    role = msg.get("role", "")
    if role == "tool":
        return True
    # Anthropic 格式：user 消息中包含 tool_result 类型的内容块
    if role == "user":
        content = msg.get("content", [])
        if isinstance(content, list):
            for block in content:
                if isinstance(block, dict) and block.get("type") == "tool_result":
                    return True
    return False


def parse_context(messages: list, system: str = "") -> dict:
    """
    解析消息列表，分析各部分的 token 占用

    参数：
        messages: 消息列表
        system: 系统提示（Anthropic 格式单独传入）

    返回：各部分 token 占用的统计信息
    """
    breakdown = {
        "system": 0,
        "tool_schema": 0,
        "history": 0,
        "tool_results": 0,
        "other": 0
    }

    # 计算系统提示 token
    if system:
        breakdown["system"] += count_tokens(system)

    message_details = []

    for i, msg in enumerate(messages):
        if not isinstance(msg, dict):
            continue

        role = msg.get("role", "unknown")
        text = _get_message_text(msg)
        tokens = count_tokens(text)

        # 分类统计
        if role == "system":
            breakdown["system"] += tokens
        elif _is_tool_message(msg):
            breakdown["tool_results"] += tokens
        elif role in ("user", "assistant"):
            breakdown["history"] += tokens
        else:
            breakdown["other"] += tokens

        # 内容预览（截取前100个字符）
        preview = text[:100].replace("\n", " ") + ("..." if len(text) > 100 else "")

        message_details.append({
            "index": i,
            "role": role,
            "tokens": tokens,
            "preview": preview,
            "is_tool": _is_tool_message(msg)
        })

    total = sum(breakdown.values())

    return {
        "total": total,
        "breakdown": breakdown,
        "messages": message_details
    }
