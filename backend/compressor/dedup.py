# 重复内容去重模块

import hashlib
import copy
import re
from backend.analyzer.token_counter import count_tokens


def _get_content_hash(msg: dict) -> str:
    """计算消息内容的 MD5 哈希值"""
    content = msg.get("content", "")
    if isinstance(content, list):
        content = str(content)
    return hashlib.md5(str(content).encode("utf-8")).hexdigest()


def _extract_file_paths(text: str) -> list:
    """从文本中提取可能的文件路径"""
    patterns = [
        r'(?:Reading file|File:|Path:|文件:)\s*([^\n]+)',
        r'`([^`]+\.[a-zA-Z]{1,10})`',
        r'(?:^|\n)([/\\][^\n\s]+\.[a-zA-Z]{1,10})',
    ]
    paths = set()
    for pattern in patterns:
        for match in re.finditer(pattern, text, re.MULTILINE):
            path = match.group(1).strip()
            if path and len(path) > 3 and "." in path:
                paths.add(path)
    return list(paths)


def _get_message_text(msg: dict) -> str:
    """获取消息的完整文本内容"""
    content = msg.get("content", "")
    if isinstance(content, str):
        return content
    return str(content)


def dedup_messages(messages: list, config: dict) -> tuple:
    """
    对消息列表执行去重操作

    参数：
        messages: 原始消息列表
        config: dedup 配置

    返回：(去重后的消息列表, 节省的 token 数)
    """
    if not config.get("enabled", True):
        return messages, 0

    exact_match = config.get("exact_match", True)
    same_file = config.get("same_file", True)

    saved_tokens = 0
    # 标记需要删除的消息索引
    to_remove = set()

    # 精确去重
    if exact_match:
        hash_to_last: dict = {}
        for i, msg in enumerate(messages):
            h = _get_content_hash(msg)
            if h in hash_to_last:
                # 将之前的记为重复，保留当前（最新的）
                to_remove.add(hash_to_last[h])
                saved_tokens += count_tokens(_get_message_text(messages[hash_to_last[h]]))
            hash_to_last[h] = i

    # 同文件去重：同一文件被多次读取，只保留最新版本
    if same_file:
        file_to_last: dict = {}
        for i, msg in enumerate(messages):
            if i in to_remove:
                continue
            role = msg.get("role", "")
            text = _get_message_text(msg)
            # 只对工具调用结果进行同文件去重
            if role in ("tool",) or (role == "user" and "tool_result" in text):
                paths = _extract_file_paths(text)
                for path in paths:
                    if path in file_to_last:
                        old_idx = file_to_last[path]
                        if old_idx not in to_remove:
                            to_remove.add(old_idx)
                            saved_tokens += count_tokens(_get_message_text(messages[old_idx]))
                    file_to_last[path] = i

    # 构建去重后的消息列表
    result = [copy.deepcopy(msg) for i, msg in enumerate(messages) if i not in to_remove]

    return result, saved_tokens
