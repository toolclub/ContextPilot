# 优先级淘汰模块，在上下文接近满时淘汰低优先级内容

import copy
from backend.analyzer.token_counter import count_tokens, count_messages_tokens


def _get_message_text(msg: dict) -> str:
    """获取消息的文本内容"""
    content = msg.get("content", "")
    if isinstance(content, str):
        return content
    return str(content)


def _is_tool_message(msg: dict) -> bool:
    """判断是否为工具调用结果"""
    role = msg.get("role", "")
    if role == "tool":
        return True
    if role == "user":
        content = msg.get("content", [])
        if isinstance(content, list):
            for block in content:
                if isinstance(block, dict) and block.get("type") == "tool_result":
                    return True
    return False


def evict_by_priority(
    messages: list,
    usage_ratio: float,
    config: dict,
    context_size: int
) -> tuple:
    """
    按优先级淘汰消息内容

    当上下文使用率超过阈值时，按 eviction_order 淘汰低优先级消息。
    系统提示和用户最新消息永远不淘汰。

    参数：
        messages: 消息列表
        usage_ratio: 当前上下文使用比例（0-1）
        config: priority_eviction 配置
        context_size: 上下文窗口大小

    返回：(淘汰后的消息列表, 节省的 token 数)
    """
    if not config.get("enabled", True):
        return messages, 0

    thresholds = config.get("thresholds", {"level1": 0.75, "level2": 0.85, "level3": 0.92})
    level1 = thresholds.get("level1", 0.75)

    # 未达到阈值，无需淘汰
    if usage_ratio < level1:
        return messages, 0

    eviction_order = config.get("eviction_order", [
        "early_history", "mcp_schema", "tool_results", "recent_history", "current_files"
    ])

    result = [copy.deepcopy(msg) for msg in messages]
    saved_tokens = 0
    total_messages = len(result)

    # 找到最后一条 user 消息的索引（永远保留）
    last_user_idx = -1
    for i in range(total_messages - 1, -1, -1):
        if result[i].get("role") == "user":
            last_user_idx = i
            break

    # 分层淘汰，直到使用率降至 level1 以下
    current_tokens = count_messages_tokens(result)
    target_tokens = int(context_size * level1 * 0.9)  # 降到阈值的90%留余量

    for eviction_type in eviction_order:
        if current_tokens <= target_tokens:
            break

        for i in range(total_messages):
            if current_tokens <= target_tokens:
                break

            msg = result[i]
            role = msg.get("role", "")

            # 系统提示不淘汰
            if role == "system":
                continue

            # 最新的用户消息不淘汰
            if i == last_user_idx:
                continue

            # 根据淘汰类型决定是否处理此消息
            should_evict = False

            if eviction_type == "early_history" and i < total_messages // 3:
                should_evict = role in ("user", "assistant") and not _is_tool_message(msg)

            elif eviction_type == "tool_results":
                should_evict = _is_tool_message(msg)

            elif eviction_type == "recent_history" and i >= total_messages // 3:
                should_evict = role in ("user", "assistant") and not _is_tool_message(msg)

            if should_evict:
                text = _get_message_text(msg)
                old_tokens = count_tokens(text)
                # 替换为简短摘要
                result[i] = copy.deepcopy(msg)
                result[i]["content"] = f"[已淘汰: {role}消息, 原约{old_tokens}tokens]"
                new_tokens = count_tokens(result[i]["content"])
                saved = old_tokens - new_tokens
                saved_tokens += saved
                current_tokens -= saved

    return result, saved_tokens
