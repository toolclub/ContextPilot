# 模型上下文窗口大小配置

# 已知模型的上下文窗口大小映射
MODEL_CONTEXT_SIZES = {
    "claude-opus-4": 200_000,
    "claude-opus-4-5": 200_000,
    "claude-sonnet-4": 200_000,
    "claude-sonnet-4-5": 200_000,
    "claude-haiku-4-5": 200_000,
    "claude-3-5-sonnet": 200_000,
    "claude-3-opus": 200_000,
    "claude-3-sonnet": 200_000,
    "claude-3-haiku": 200_000,
    "gpt-4o": 128_000,
    "gpt-4-turbo": 128_000,
    "gpt-4": 8_192,
    "gpt-3.5-turbo": 16_385,
    "o1": 200_000,
    "o3": 200_000,
    "deepseek-chat": 128_000,
    "deepseek-coder": 128_000,
}

# 默认上下文窗口大小
DEFAULT_CONTEXT_SIZE = 128_000


def get_context_size(model: str) -> int:
    """根据模型名推断上下文窗口大小"""
    # 精确匹配
    if model in MODEL_CONTEXT_SIZES:
        return MODEL_CONTEXT_SIZES[model]
    # 前缀匹配
    for key, size in MODEL_CONTEXT_SIZES.items():
        if model.startswith(key):
            return size
    return DEFAULT_CONTEXT_SIZE
