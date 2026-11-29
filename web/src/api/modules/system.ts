import { httpRoot } from '@/api/client'

/** GET /health 响应（src/main.py）。 */
export interface HealthResponse {
  status: string
}

/** 探测后端存活，用于 T29 代理链路验收：开发期由 Vite 代理 /health → 8000。 */
export function getHealth(): Promise<HealthResponse> {
  return httpRoot.get<HealthResponse>('/health', { timeout: 5000 })
}
