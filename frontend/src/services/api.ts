
const API_BASE = (
  import.meta.env.VITE_API_BASE_URL || ''
).replace(/\/+$/, '')

async function request<T>(
  endpoint: string,
  payload?: Record<string, unknown>,
  timeoutMs = 30000
): Promise<T> {
  const controller = new AbortController()
  const timeout = setTimeout(
    () => controller.abort(),
    timeoutMs
  )

  try {
    const response = await fetch(`${API_BASE}${endpoint}`, {
      method: payload === undefined ? 'GET' : 'POST',

      headers: {
        ...(payload === undefined
          ? {}
          : { 'Content-Type': 'application/json' }),
        Accept: 'application/json'
      },

      body: payload === undefined
        ? undefined
        : JSON.stringify(payload),

      signal: controller.signal
    })

    if (!response.ok) {
      const details = await response.json().catch(() => null)

      if (
        payload &&
        typeof payload.model_id === 'string' &&
        (
          endpoint === '/api/models/analyze' ||
          endpoint === '/api/models/compare'
        ) &&
        details?.status === 'EVIDENCE_EXECUTION_BLOCKED'
      ) {
        return details as T
      }

      const reason =
        details?.reason ||
        details?.error ||
        details?.message ||
        `Backend returned HTTP ${response.status}`

      throw new Error(
        typeof reason === 'string'
          ? reason
          : JSON.stringify(reason)
      )
    }

    const contentType = response.headers.get('content-type')

    if (!contentType?.includes('application/json')) {
      throw new Error(
        'Backend returned an unexpected response'
      )
    }

    return await response.json() as T

  } catch (error) {
    if (
      error instanceof Error &&
      error.name === 'AbortError'
    ) {
      throw new Error('Backend connection timed out')
    }

    throw error

  } finally {
    clearTimeout(timeout)
  }
}

// ==========================================
// CORE REASONING API
// ==========================================

export const api = {
  ingest: (text: string) =>
    request<unknown>('/api/ingest', { text }),

  health: () =>
    request<unknown>('/api/health'),

  analyze: (payload: Record<string, unknown>) =>
    request<unknown>('/api/analyze', payload),

  historicalAnalyze: (payload: Record<string, unknown>) =>
    request<unknown>('/api/historical/analyze', payload),

  compare: (payload: Record<string, unknown>) =>
    request<unknown>('/api/compare', payload)
}

// ==========================================
// KNOWLEDGE MODEL API
// ==========================================

export type KnowledgeModel = Record<string, unknown>

export type ContextFacts = Record<string, unknown>

export const modelApi = {
  validate: (model: KnowledgeModel) =>
    request<unknown>('/api/models/validate', {
      model
    }),

  analyze: (
    model: KnowledgeModel,
    version: string,
    facts: ContextFacts
  ) =>
    request<unknown>('/api/models/analyze', {
      model,
      version,
      facts
    }),

  compare: (
    model: KnowledgeModel,
    beforeVersion: string,
    afterVersion: string,
    facts: ContextFacts
  ) =>
    request<unknown>('/api/models/compare', {
      model,
      before_version: beforeVersion,
      after_version: afterVersion,
      facts
    })
}

// ==========================================
// KNOWLEDGE STUDIO API
// ==========================================

export const studioApi = {
  aiStatus: () =>
    request<unknown>('/api/ai/status'),

  propose: (payload: Record<string, unknown>) =>
    request<unknown>(
      '/api/models/propose',
      payload,
      180000
    ),

  construct: (payload: Record<string, unknown>) =>
    request<unknown>('/api/models/construct', payload),

  catalogue: () =>
    request<unknown>('/api/models/catalogue'),

  register: (
    model: KnowledgeModel,
    sources: {
      source_id: string
      reference: string
      text: string
    }[]
  ) =>
    request<unknown>('/api/models/register', {
      model,
      sources
    }),

  retrieve: (modelId: string) =>
    request<unknown>('/api/models/retrieve', {
      model_id: modelId,
      include_evidence: true
    }),

  analyzeRegistered: (
    modelId: string,
    version: string,
    facts: ContextFacts
  ) =>
    request<unknown>('/api/models/analyze', {
      model_id: modelId,
      version,
      facts
    }),

  compareRegistered: (
    modelId: string,
    beforeVersion: string,
    afterVersion: string,
    facts: ContextFacts
  ) =>
    request<unknown>('/api/models/compare', {
      model_id: modelId,
      before_version: beforeVersion,
      after_version: afterVersion,
      facts
    })
}
