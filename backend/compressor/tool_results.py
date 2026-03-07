# 工具调用结果裁剪模块

import json
import copy
import re


def _is_code_content(text: str) -> bool:
    """判断文本是否主要是代码内容"""
    # 检测代码特征：换行多、含常见代码关键词
    if text.count("\n") < 5:
        return False
    code_keywords = ["def ", "class ", "function ", "import ", "from ", "const ", "let ", "var ", "return ", "if ", "for "]
    matches = sum(1 for kw in code_keywords if kw in text)
    return matches >= 2


def _is_error_content(text: str) -> bool:
    """判断是否为错误输出"""
    error_patterns = ["Error", "Exception", "Traceback", "STDERR", "stderr", "fatal", "FATAL"]
    return any(p in text for p in error_patterns)


def _truncate_code(text: str, max_lines: int) -> str:
    """按行数截断代码"""
    lines = text.split("\n")
    if len(lines) <= max_lines:
        return text
    truncated = lines[:max_lines]
    truncated.append(f"\n[... 省略 {len(lines) - max_lines} 行 ...]")
    return "\n".join(truncated)


def _truncate_command_output(text: str, head_lines: int, tail_lines: int) -> str:
    """截断命令输出，保留头尾"""
    lines = text.split("\n")
    total = len(lines)
    keep = head_lines + tail_lines

    if total <= keep:
        return text

    omitted = total - keep
    result_lines = (
        lines[:head_lines]
        + [f"\n[... 省略 {omitted} 行 ...]\n"]
        + lines[total - tail_lines:]
    )
    return "\n".join(result_lines)


def _truncate_json_values(obj, max_value_length: int):
    """递归截断 JSON 对象中过长的字符串值"""
    if isinstance(obj, dict):
        return {k: _truncate_json_values(v, max_value_length) for k, v in obj.items()}
    elif isinstance(obj, list):
        return [_truncate_json_values(item, max_value_length) for item in obj]
    elif isinstance(obj, str) and len(obj) > max_value_length:
        return obj[:max_value_length] + f"...[截断，原长{len(obj)}字符]"
    return obj


def _trim_text_content(text: str, config: dict) -> str:
    """根据配置裁剪文本内容"""
    if not text:
        return text

    # 错误输出完整保留
    if _is_error_content(text) and config.get("command_output", {}).get("keep_errors", True):
        return text

    # 尝试解析为 JSON
    try:
        obj = json.loads(text)
        max_val_len = config.get("json", {}).get("max_value_length", 100)
        trimmed = _truncate_json_values(obj, max_val_len)
        return json.dumps(trimmed, ensure_ascii=False)
    except (json.JSONDecodeError, TypeError):
        pass

    # 代码内容处理
    if _is_code_content(text):
        max_lines = config.get("code_file", {}).get("max_lines", 150)
        return _truncate_code(text, max_lines)

    # 普通命令输出
    cmd_config = config.get("command_output", {})
    head_lines = cmd_config.get("head_lines", 30)
    tail_lines = cmd_config.get("tail_lines", 30)
    return _truncate_command_output(text, head_lines, tail_lines)


def trim_tool_results(messages: list, config: dict) -> list:
    """
    裁剪工具调用结果

    参数：
        messages: 消息列表
        config: tool_result_trimming 配置

    返回：裁剪后的消息列表
    """
    if not config.get("enabled", True):
        return messages

    result = []
    for msg in messages:
        if not isinstance(msg, dict):
            result.append(msg)
            continue

        role = msg.get("role", "")
        new_msg = copy.deepcopy(msg)

        # 处理 OpenAI 格式的 tool 消息
        if role == "tool":
            content = new_msg.get("content", "")
            if isinstance(content, str):
                new_msg["content"] = _trim_text_content(content, config)
            result.append(new_msg)
            continue

        # 处理 Anthropic 格式的 tool_result 内容块
        if role == "user":
            content = new_msg.get("content", [])
            if isinstance(content, list):
                new_content = []
                for block in content:
                    if isinstance(block, dict) and block.get("type") == "tool_result":
                        new_block = copy.deepcopy(block)
                        block_content = new_block.get("content", "")
                        if isinstance(block_content, str):
                            new_block["content"] = _trim_text_content(block_content, config)
                        elif isinstance(block_content, list):
                            # 嵌套内容块
                            trimmed_blocks = []
                            for sub in block_content:
                                if isinstance(sub, dict) and sub.get("type") == "text":
                                    sub_copy = copy.deepcopy(sub)
                                    sub_copy["text"] = _trim_text_content(sub_copy.get("text", ""), config)
                                    trimmed_blocks.append(sub_copy)
                                else:
                                    trimmed_blocks.append(sub)
                            new_block["content"] = trimmed_blocks
                        new_content.append(new_block)
                    else:
                        new_content.append(block)
                new_msg["content"] = new_content

        result.append(new_msg)

    return result
