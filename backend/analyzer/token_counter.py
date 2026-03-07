# Token 计数模块，使用 tiktoken 计算文本 token 数

import tiktoken

# 默认使用 cl100k_base 编码（GPT-4/Claude 近似值）
try:
    _encoder = tiktoken.get_encoding("cl100k_base")
except Exception:
    _encoder = None


def count_tokens(text: str) -> int:
    """计算文本的 token 数量"""
    if not text:
        return 0
    try:
        if _encoder:
            return len(_encoder.encode(text))
        else:
            # 粗略估算：每4个字符约1个token
            return len(text) // 4
    except Exception:
        # 备用估算
        return len(text) // 4


def count_messages_tokens(messages: list) -> int:
    """计算消息列表总 token 数"""
    total = 0
    for msg in messages:
        if not isinstance(msg, dict):
            continue
        content = msg.get("content", "")
        if isinstance(content, str):
            total += count_tokens(content)
        elif isinstance(content, list):
            # Anthropic 格式：content 是块列表
            for block in content:
                if isinstance(block, dict):
                    text = block.get("text", "") or block.get("content", "")
                    if isinstance(text, str):
                        total += count_tokens(text)
                    elif isinstance(text, list):
                        # 嵌套内容块
                        for sub in text:
                            if isinstance(sub, dict):
                                total += count_tokens(str(sub.get("text", "")))
    return total
