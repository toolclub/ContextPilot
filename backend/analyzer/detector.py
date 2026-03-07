# 重复内容检测模块

import hashlib
import re
from .token_counter import count_tokens


def _get_content_hash(msg: dict) -> str:
    """计算消息内容的哈希值"""
    content = msg.get("content", "")
    if isinstance(content, list):
        # 将列表内容序列化为字符串后计算哈希
        content = str(content)
    return hashlib.md5(str(content).encode("utf-8")).hexdigest()


def _extract_file_path(text: str) -> list:
    """从工具调用结果中提取文件路径"""
    # 匹配常见文件路径模式
    patterns = [
        r'(?:Reading file|File:|Path:)\s*([^\n]+)',
        r'`([^`]+\.[a-zA-Z]{1,5})`',
        r'(?:^|\n)([/\\][^\n]+\.[a-zA-Z]{1,5})',
    ]
    paths = []
    for pattern in patterns:
        matches = re.findall(pattern, text)
        paths.extend(matches)
    return paths


def detect_duplicates(messages: list) -> dict:
    """
    检测消息列表中的重复内容

    返回：
        {
            "exact_duplicates": [重复消息的索引列表],
            "file_duplicates": {文件路径: [消息索引列表]},
            "saved_tokens": 可节省的 token 数
        }
    """
    # 精确去重：计算每条消息的哈希
    hash_to_indices: dict = {}
    for i, msg in enumerate(messages):
        h = _get_content_hash(msg)
        if h not in hash_to_indices:
            hash_to_indices[h] = []
        hash_to_indices[h].append(i)

    # 找出有重复的消息索引（保留最后一条，标记其他为重复）
    exact_duplicate_indices = []
    saved_tokens = 0
    for h, indices in hash_to_indices.items():
        if len(indices) > 1:
            # 保留最后一条，其余标记为重复
            for idx in indices[:-1]:
                exact_duplicate_indices.append(idx)
                content = messages[idx].get("content", "")
                if isinstance(content, list):
                    content = str(content)
                saved_tokens += count_tokens(str(content))

    # 同文件重复检测：检测工具调用结果中同一文件被读取多次
    file_to_indices: dict = {}
    for i, msg in enumerate(messages):
        role = msg.get("role", "")
        content = msg.get("content", "")
        if isinstance(content, list):
            content = str(content)

        # 只检测工具调用结果
        if role in ("tool",) or (role == "user" and "tool_result" in str(content)):
            paths = _extract_file_path(str(content))
            for path in paths:
                path = path.strip()
                if path and len(path) > 3:
                    if path not in file_to_indices:
                        file_to_indices[path] = []
                    file_to_indices[path].append(i)

    # 只保留有多次读取的文件
    file_duplicates = {
        path: indices for path, indices in file_to_indices.items()
        if len(indices) > 1
    }

    return {
        "exact_duplicates": exact_duplicate_indices,
        "file_duplicates": file_duplicates,
        "saved_tokens": saved_tokens
    }
