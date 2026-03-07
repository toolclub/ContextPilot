# 对话历史滑动压缩模块

import re
import copy


def _is_code_block(text: str) -> bool:
    """判断文本是否主要是代码块"""
    return "```" in text


def _compress_code_blocks(text: str, threshold: int) -> str:
    """
    压缩文本中超过阈值行数的代码块

    将长代码块替换为 [代码块: {语言}, 约{行数}行]
    """
    def replace_code_block(match):
        lang = match.group(1) or "代码"
        code = match.group(2)
        lines = code.strip().split("\n")
        line_count = len(lines)
        if line_count >= threshold:
            return f"[代码块: {lang}, 约{line_count}行]"
        return match.group(0)

    # 匹配代码块 ```lang\n...\n```
    pattern = r'```(\w*)\n(.*?)```'
    return re.sub(pattern, replace_code_block, text, flags=re.DOTALL)


def _is_tool_message(msg: dict) -> bool:
    """判断消息是否为工具调用结果"""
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


def _get_text(msg: dict) -> str:
    """获取消息的文本内容"""
    content = msg.get("content", "")
    if isinstance(content, str):
        return content
    return str(content)


def _has_preserve_keyword(text: str, keywords: list) -> bool:
    """检查文本是否包含需要保留的关键词"""
    text_lower = text.lower()
    return any(kw.lower() in text_lower for kw in keywords)


def compress_history(
    messages: list,
    keep_recent_turns: int = 8,
    summary_max_chars: int = 150,
    code_block_threshold: int = 10,
    preserve_keywords: list = None
) -> list:
    """
    压缩对话历史

    保留最近 keep_recent_turns 轮完整对话，
    对更早的消息进行摘要压缩。

    参数：
        messages: 原始消息列表
        keep_recent_turns: 保留最近几轮完整对话
        summary_max_chars: 摘要最大字符数
        code_block_threshold: 代码块折叠行数阈值
        preserve_keywords: 包含这些关键词的消息不压缩

    返回：压缩后的消息列表
    """
    if preserve_keywords is None:
        preserve_keywords = []

    if not messages:
        return messages

    # 计算需要压缩的消息范围
    # 一轮 = 一条 user + 一条 assistant
    # 找到最近 keep_recent_turns 轮的起始位置
    turn_count = 0
    keep_start = 0

    # 从后往前数轮次
    i = len(messages) - 1
    while i >= 0 and turn_count < keep_recent_turns:
        if messages[i].get("role") == "user":
            turn_count += 1
        i -= 1
    keep_start = max(0, i + 1)

    # 压缩 keep_start 之前的消息
    compressed = []
    for idx, msg in enumerate(messages):
        if idx >= keep_start:
            # 保留最近的消息，不压缩
            compressed.append(copy.deepcopy(msg))
            continue

        role = msg.get("role", "")
        text = _get_text(msg)

        # 包含保留关键词的消息不压缩
        if _has_preserve_keyword(text, preserve_keywords):
            compressed.append(copy.deepcopy(msg))
            continue

        # 工具调用结果：替换为简短占位符
        if _is_tool_message(msg):
            byte_size = len(text.encode("utf-8"))
            new_msg = copy.deepcopy(msg)
            if isinstance(new_msg.get("content"), list):
                new_msg["content"] = f"[工具结果: 约{byte_size}字节]"
            else:
                new_msg["content"] = f"[工具结果: 约{byte_size}字节]"
            compressed.append(new_msg)
            continue

        # system 消息：不压缩
        if role == "system":
            compressed.append(copy.deepcopy(msg))
            continue

        # user 消息：保留前 summary_max_chars 字符
        if role == "user":
            new_msg = copy.deepcopy(msg)
            if isinstance(new_msg.get("content"), str):
                content = new_msg["content"]
                if len(content) > summary_max_chars:
                    new_msg["content"] = content[:summary_max_chars] + "...[已截断]"
            compressed.append(new_msg)
            continue

        # assistant 消息：压缩代码块，截断纯文本
        if role == "assistant":
            new_msg = copy.deepcopy(msg)
            if isinstance(new_msg.get("content"), str):
                content = new_msg["content"]
                # 先压缩代码块
                content = _compress_code_blocks(content, code_block_threshold)
                # 截断纯文本部分（保留前200字符）
                max_len = max(summary_max_chars, 200)
                if len(content) > max_len:
                    content = content[:max_len] + "...[已截断]"
                new_msg["content"] = content
            compressed.append(new_msg)
            continue

        # 其他角色：直接保留
        compressed.append(copy.deepcopy(msg))

    return compressed
