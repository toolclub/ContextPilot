# 压缩决策引擎，按策略顺序执行各压缩步骤

from backend.storage import json_store
from backend.analyzer.token_counter import count_messages_tokens
from .dedup import dedup_messages
from .tool_results import trim_tool_results
from .history import compress_history
from .priority import evict_by_priority


def compress(messages: list, context_size: int) -> tuple:
    """
    执行压缩流程

    按顺序执行：去重 -> 工具结果裁剪 -> 历史压缩 -> 优先级淘汰

    参数：
        messages: 原始消息列表
        context_size: 上下文窗口大小（token数）

    返回：(压缩后的消息列表, 压缩统计信息)
    """
    # 实时读取策略配置（支持热更新）
    strategies = json_store.get_strategies()

    original_tokens = count_messages_tokens(messages)
    current_messages = messages
    total_saved = 0
    actions = []

    # 1. 去重
    dedup_config = strategies.get("dedup", {})
    if dedup_config.get("enabled", True):
        current_messages, saved = dedup_messages(current_messages, dedup_config)
        if saved > 0:
            total_saved += saved
            actions.append({"action": "dedup", "saved_tokens": saved})

    # 2. 工具结果裁剪
    tool_config = strategies.get("tool_result_trimming", {})
    if tool_config.get("enabled", True):
        before = count_messages_tokens(current_messages)
        current_messages = trim_tool_results(current_messages, tool_config)
        saved = before - count_messages_tokens(current_messages)
        if saved > 0:
            total_saved += saved
            actions.append({"action": "tool_result_trimming", "saved_tokens": saved})

    # 3. 历史压缩
    history_config = strategies.get("history_compression", {})
    if history_config.get("enabled", True):
        before = count_messages_tokens(current_messages)
        current_messages = compress_history(
            current_messages,
            keep_recent_turns=history_config.get("keep_recent_turns", 8),
            summary_max_chars=history_config.get("summary_max_chars", 150),
            code_block_threshold=history_config.get("code_block_threshold", 10),
            preserve_keywords=history_config.get("preserve_keywords", [])
        )
        saved = before - count_messages_tokens(current_messages)
        if saved > 0:
            total_saved += saved
            actions.append({"action": "history_compression", "saved_tokens": saved})

    # 4. 优先级淘汰（仅在超阈值时触发）
    eviction_config = strategies.get("priority_eviction", {})
    if eviction_config.get("enabled", True):
        current_tokens = count_messages_tokens(current_messages)
        usage_ratio = current_tokens / context_size if context_size > 0 else 0
        level1 = eviction_config.get("thresholds", {}).get("level1", 0.75)

        if usage_ratio >= level1:
            current_messages, saved = evict_by_priority(
                current_messages, usage_ratio, eviction_config, context_size
            )
            if saved > 0:
                total_saved += saved
                actions.append({"action": "priority_eviction", "saved_tokens": saved})

    # 计算最终统计
    final_tokens = count_messages_tokens(current_messages)

    stats = {
        "original_tokens": original_tokens,
        "final_tokens": final_tokens,
        "saved_tokens": total_saved,
        "compression_ratio": round(total_saved / original_tokens, 3) if original_tokens > 0 else 0,
        "actions": actions
    }

    return current_messages, stats
