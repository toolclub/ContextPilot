# JSON 文件存储模块，线程安全

import json
import threading
import os
from pathlib import Path
from typing import Any, Optional

# 数据目录根路径
DATA_DIR = Path(__file__).parent.parent.parent / "data"

# 全局写入锁，防止并发写入冲突
_write_lock = threading.Lock()

# 内存缓存，避免频繁读取文件
_cache: dict = {}
_cache_lock = threading.Lock()


def _ensure_dir(path: Path):
    """确保目录存在"""
    path.parent.mkdir(parents=True, exist_ok=True)


def read_json(file_path: Path) -> Optional[dict]:
    """读取 JSON 文件，返回 None 如果文件不存在"""
    try:
        with open(file_path, "r", encoding="utf-8") as f:
            return json.load(f)
    except FileNotFoundError:
        return None
    except json.JSONDecodeError:
        return None


def write_json(file_path: Path, data: Any):
    """线程安全地写入 JSON 文件"""
    _ensure_dir(file_path)
    with _write_lock:
        with open(file_path, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
    # 更新缓存
    with _cache_lock:
        _cache[str(file_path)] = data


# 默认全局设置
DEFAULT_SETTINGS = {
    "proxy_port": 8090,
    "dashboard_port": 3000,
    "target_url": "https://api.anthropic.com",
    "auto_open_browser": True,
    "notifications": {
        "context_warn": True,
        "duplicate_detected": True
    },
    "context_window": {
        "mode": "auto",
        "manual_size": 200000
    }
}


def get_settings() -> dict:
    """读取全局设置，不存在则创建默认值"""
    settings_path = DATA_DIR / "settings.json"
    # 先检查缓存
    with _cache_lock:
        if str(settings_path) in _cache:
            return _cache[str(settings_path)]
    data = read_json(settings_path)
    if data is None:
        data = DEFAULT_SETTINGS.copy()
        write_json(settings_path, data)
    else:
        with _cache_lock:
            _cache[str(settings_path)] = data
    return data


def save_settings(data: dict):
    """保存全局设置"""
    settings_path = DATA_DIR / "settings.json"
    write_json(settings_path, data)


def get_strategies() -> dict:
    """读取压缩策略配置，不存在则使用均衡预设"""
    strategies_path = DATA_DIR / "strategies.json"
    # 先检查缓存
    with _cache_lock:
        if str(strategies_path) in _cache:
            return _cache[str(strategies_path)]
    data = read_json(strategies_path)
    if data is None:
        # 使用均衡预设作为默认策略
        data = get_preset("balanced")
        if data:
            write_json(strategies_path, data)
    else:
        with _cache_lock:
            _cache[str(strategies_path)] = data
    return data or {}


def save_strategies(data: dict):
    """保存压缩策略配置，同时更新缓存"""
    strategies_path = DATA_DIR / "strategies.json"
    write_json(strategies_path, data)
    # 立即更新缓存，实现热更新
    with _cache_lock:
        _cache[str(strategies_path)] = data


def get_preset(name: str) -> Optional[dict]:
    """读取指定预设配置"""
    preset_path = DATA_DIR / "presets" / f"{name}.json"
    return read_json(preset_path)


def list_presets() -> list:
    """列出所有可用预设"""
    presets_dir = DATA_DIR / "presets"
    if not presets_dir.exists():
        return []
    presets = []
    for f in presets_dir.glob("*.json"):
        data = read_json(f)
        if data:
            presets.append({
                "name": data.get("name", f.stem),
                "label": data.get("label", f.stem),
                "description": data.get("description", "")
            })
    return presets


def save_session(session_id: str, data: dict):
    """保存 session 数据（只存统计数字，不存对话内容）"""
    session_path = DATA_DIR / "sessions" / f"{session_id}.json"
    write_json(session_path, data)


def get_session(session_id: str) -> Optional[dict]:
    """读取指定 session 数据"""
    session_path = DATA_DIR / "sessions" / f"{session_id}.json"
    return read_json(session_path)


def list_sessions() -> list:
    """列出所有 session，按时间倒序"""
    sessions_dir = DATA_DIR / "sessions"
    if not sessions_dir.exists():
        return []
    sessions = []
    for f in sorted(sessions_dir.glob("*.json"), reverse=True):
        data = read_json(f)
        if data:
            sessions.append(data)
    return sessions


def clear_sessions():
    """清除所有 session 历史文件"""
    sessions_dir = DATA_DIR / "sessions"
    if sessions_dir.exists():
        for f in sessions_dir.glob("*.json"):
            f.unlink()
    # 清除缓存中的 session 数据
    with _cache_lock:
        keys_to_del = [k for k in _cache if "sessions" in k]
        for k in keys_to_del:
            del _cache[k]
