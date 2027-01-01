export interface AnalyzeResponse {
  candidate?: unknown
  missing_fields?: unknown
  evidence_graph?: unknown
  verification_gate?: unknown
}

export interface CompareResponse {
  outcome_changed?: unknown
  lost_core_attributes?: unknown
  model_removed_questions?: unknown
}

export type ConnectionStatus =
  | 'checking'
  | 'connected'
  | 'offline'
  | 'error'
