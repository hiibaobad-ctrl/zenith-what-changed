const API_BASE = (
  import.meta.env.VITE_API_BASE_URL || ''
).replace(/\/+$/, '')

async function request<T>(
  endpoint: string,
  payload?: Record<string, unknown>
): Promise<T> {
  const controller = new AbortController()
  const timeout = setTimeout(() => controller.abort(), 30000)

  try {
    const response = await fetch(`${API_BASE}${endpoint}`, {
      method: payload === undefined ? 'GET' : 'POST',
      headers: {
        'Content-Type': 'application/json',
        Accept: 'application/json'
      },
      body: payload === undefined
        ? undefined
        : JSON.stringify(payload),
      signal: controller.signal
    })

    if (!response.ok) {
      throw new Error(`Backend returned HTTP ${response.status}`)
    }

    const contentType = response.headers.get('content-type')

    if (!contentType?.includes('application/json')) {
      throw new Error('Backend returned an unexpected response')
    }

    return await response.json() as T
  } catch (error) {
    if (error instanceof Error && error.name === 'AbortError') {
      throw new Error('Backend connection timed out')
    }
    throw error
  } finally {
    clearTimeout(timeout)
  }
}

export const api = {
  ingest: (text: string) =>
    request<unknown>('/api/ingest', { text }),

  health: () => request<unknown>('/api/health'),

  analyze: (payload: Record<string, unknown>) =>
    request<unknown>('/api/analyze', payload),

  compare: (payload: Record<string, unknown>) =>
    request<unknown>('/api/compare', payload)
}
