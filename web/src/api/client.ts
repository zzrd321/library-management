import axios from 'axios'
import type { AxiosError, AxiosInstance, AxiosRequestConfig } from 'axios'
import { ElMessage } from 'element-plus'

import { clearSession, readToken } from '@/api/session'

/** 后端统一错误体：{ code, message, details }；422 默认体为 { detail: [...] }。 */
export interface ApiErrorBody {
  code?: string
  message?: string
  details?: unknown
  detail?: unknown
}

export class ApiError extends Error {
  readonly code: string
  readonly status: number
  readonly details: unknown

  constructor(message: string, code: string, status: number, details?: unknown) {
    super(message)
    this.name = 'ApiError'
    this.code = code
    this.status = status
    this.details = details
  }
}

interface NormalizedError {
  message: string
  code: string
  status: number
  details: unknown
}

function normalizeError(error: AxiosError<ApiErrorBody>): NormalizedError {
  const status = error.response?.status ?? 0
  const body = error.response?.data

  if (status === 0) {
    return {
      message: '无法连接后端服务，请确认 8000 端口已启动',
      code: 'NETWORK_ERROR',
      status,
      details: error.message,
    }
  }
  if (status === 401) {
    return { message: body?.message ?? '登录已失效，请重新登录', code: body?.code ?? 'UNAUTHORIZED', status, details: body?.details }
  }
  if (status === 403) {
    return { message: body?.message ?? '没有权限执行该操作', code: body?.code ?? 'PERMISSION_DENIED', status, details: body?.details }
  }
  if (status === 422) {
    return { message: '提交的参数不合法', code: 'VALIDATION_FAILED', status, details: body?.detail ?? body?.details }
  }
  if (body?.message) {
    return { message: body.message, code: body.code ?? 'ERROR', status, details: body.details }
  }
  return { message: error.message || `请求失败（HTTP ${status}）`, code: 'ERROR', status, details: undefined }
}

let redirectingToLogin = false
let unauthorizedHandler: (() => Promise<unknown> | void) | null = null

/**
 * 由 main.ts 注册「401 后做什么」（清会话 + 跳登录）。
 * 用回调而不是直接 import router，避免 client ↔ router ↔ views 的循环依赖
 * （也避免 Vite 报 INEFFECTIVE_DYNAMIC_IMPORT）。
 */
export function setUnauthorizedHandler(handler: () => Promise<unknown> | void): void {
  unauthorizedHandler = handler
}

async function handleResponseError(error: AxiosError<ApiErrorBody>): Promise<never> {
  const info = normalizeError(error)

  // 401 统一清会话并回登录页，避免多请求并发时反复跳转（死循环保护）。
  if (info.status === 401) {
    clearSession()
    if (!redirectingToLogin) {
      redirectingToLogin = true
      try {
        await unauthorizedHandler?.()
      } finally {
        redirectingToLogin = false
      }
    }
    ElMessage.warning(info.message)
  } else {
    ElMessage.error(info.message)
  }

  throw new ApiError(info.message, info.code, info.status, info.details)
}

export interface HttpClient {
  readonly axios: AxiosInstance
  get<T>(url: string, config?: AxiosRequestConfig): Promise<T>
  post<T>(url: string, data?: unknown, config?: AxiosRequestConfig): Promise<T>
  put<T>(url: string, data?: unknown, config?: AxiosRequestConfig): Promise<T>
  patch<T>(url: string, data?: unknown, config?: AxiosRequestConfig): Promise<T>
  delete<T>(url: string, config?: AxiosRequestConfig): Promise<T>
}

function createClient(baseURL: string, timeout: number): HttpClient {
  const instance = axios.create({ baseURL, timeout })

  instance.interceptors.request.use((config) => {
    const token = readToken()
    if (token) {
      config.headers.set('Authorization', `Bearer ${token}`)
    }
    return config
  })

  instance.interceptors.response.use((response) => response, handleResponseError)

  const unwrap = <T,>(request: Promise<{ data: T }>): Promise<T> =>
    request.then((response) => response.data)

  return {
    axios: instance,
    get: <T,>(url: string, config?: AxiosRequestConfig) => unwrap(instance.get<T>(url, config)),
    post: <T,>(url: string, data?: unknown, config?: AxiosRequestConfig) =>
      unwrap(instance.post<T>(url, data, config)),
    put: <T,>(url: string, data?: unknown, config?: AxiosRequestConfig) =>
      unwrap(instance.put<T>(url, data, config)),
    patch: <T,>(url: string, data?: unknown, config?: AxiosRequestConfig) =>
      unwrap(instance.patch<T>(url, data, config)),
    delete: <T,>(url: string, config?: AxiosRequestConfig) => unwrap(instance.delete<T>(url, config)),
  }
}

/**
 * 业务接口：基址以 B 冻结的 OpenAPI 为准，当前实际前缀是 /api/v1（docs/api/openapi.json）。
 * - 开发：Vite 把 /api 原样转发到 127.0.0.1:8000（不剥前缀，见 vite.config.ts）
 * - 生产：FastAPI 同源托管，路径不变（T39）
 * 业务代码一律写 `http.get('/readers')`，禁止出现 localhost:8000。
 */
export const http = createClient('/api/v1', 15000)

/** 同源根路径接口（如 GET /health），不带 /api/v1 前缀；生产期同源直达。 */
export const httpRoot = createClient('/', 8000)

export default http
