// REST API 封装，提供统一的请求方法
const BASE_URL = '/api'

async function request(method, path, body = null) {
  const options = {
    method,
    headers: { 'Content-Type': 'application/json' }
  }
  if (body !== null) {
    options.body = JSON.stringify(body)
  }
  try {
    const res = await fetch(`${BASE_URL}${path}`, options)
    if (!res.ok) {
      const err = await res.json().catch(() => ({ error: res.statusText }))
      throw new Error(err.error || `请求失败: ${res.status}`)
    }
    return await res.json()
  } catch (e) {
    console.error(`[ContextPilot] API 请求失败 ${method} ${path}:`, e)
    throw e
  }
}

export function useApi() {
  return {
    get: (path) => request('GET', path),
    post: (path, body) => request('POST', path, body),
    put: (path, body) => request('PUT', path, body),
    del: (path) => request('DELETE', path)
  }
}
