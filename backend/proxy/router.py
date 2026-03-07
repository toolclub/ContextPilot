# 请求路由识别模块，根据路径识别 API 类型


def detect_api_type(path: str) -> str:
    """
    根据请求路径识别 API 类型

    返回：'anthropic'、'openai' 或 'unknown'
    """
    if "/v1/messages" in path:
        return "anthropic"
    elif "/v1/chat/completions" in path:
        return "openai"
    else:
        return "unknown"
