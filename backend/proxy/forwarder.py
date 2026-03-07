# 异步 HTTP 转发模块，将请求转发到目标 API

import httpx
from fastapi import Request
from fastapi.responses import StreamingResponse, Response
from typing import AsyncGenerator

# 全局复用的 HTTP 客户端（生命周期内不关闭）
_client: httpx.AsyncClient = None


def get_client() -> httpx.AsyncClient:
    """获取全局 HTTP 客户端（懒初始化）"""
    global _client
    if _client is None or _client.is_closed:
        _client = httpx.AsyncClient(
            timeout=httpx.Timeout(300.0),  # 5分钟超时
            follow_redirects=True,
            limits=httpx.Limits(max_connections=100, max_keepalive_connections=20)
        )
    return _client


async def close_client():
    """关闭全局 HTTP 客户端"""
    global _client
    if _client and not _client.is_closed:
        await _client.aclose()
        _client = None


def _build_headers(request: Request) -> dict:
    """
    构建转发请求的 headers

    原样透传所有 headers，去掉 host 和 content-length
    （让 httpx 自动设置这两个值）
    """
    headers = {}
    skip_headers = {"host", "content-length", "transfer-encoding"}
    for key, value in request.headers.items():
        if key.lower() not in skip_headers:
            headers[key] = value
    return headers


async def _stream_response(response: httpx.Response) -> AsyncGenerator[bytes, None]:
    """异步生成 streaming 响应的数据块"""
    async for chunk in response.aiter_bytes():
        yield chunk


async def forward_request(
    request: Request,
    target_url: str,
    modified_body: bytes = None
) -> Response:
    """
    将请求转发到目标 URL

    参数：
        request: 原始 FastAPI 请求
        target_url: 目标 URL（完整路径，含 path 和 query）
        modified_body: 替换后的请求体（None 则使用原始 body）

    返回：转发的响应（支持 streaming）
    """
    client = get_client()
    headers = _build_headers(request)

    # 使用修改后的 body 或原始 body
    body = modified_body if modified_body is not None else await request.body()

    # 构建转发请求
    req = client.build_request(
        method=request.method,
        url=target_url,
        headers=headers,
        content=body,
        params=dict(request.query_params)
    )

    # 发送请求，不自动读取响应体（支持 streaming）
    response = await client.send(req, stream=True)

    # 构建响应 headers
    # 去掉 transfer-encoding（避免与 StreamingResponse 冲突）
    # 去掉 content-encoding（httpx 的 aiter_bytes/aread 已自动解压，不能重复告知客户端再解压）
    response_headers = dict(response.headers)
    response_headers.pop("transfer-encoding", None)
    response_headers.pop("content-encoding", None)

    # 检查是否为 streaming 响应（SSE）
    content_type = response.headers.get("content-type", "")
    is_streaming = "text/event-stream" in content_type

    if is_streaming:
        # Streaming 响应：逐块转发
        return StreamingResponse(
            _stream_response(response),
            status_code=response.status_code,
            headers=response_headers,
            media_type="text/event-stream"
        )
    else:
        # 非 streaming：读取完整响应后返回
        content = await response.aread()
        await response.aclose()
        return Response(
            content=content,
            status_code=response.status_code,
            headers=response_headers,
            media_type=content_type or "application/json"
        )
