export type JsonRecord = Record<string, unknown>

export interface ContextGranule {
  value?: unknown
  size?: number
  known_outcomes?: unknown[]
  unresolved?: boolean
  decision_preserving?: boolean
  entropy?: number
}

export interface Refinement {
  status?: string
  refinement_field?: string | null
  information_gain?: Record<string, number>
  inspection?: {
    size?: number
    entropy?: number
    decision_preserving?: boolean
    unresolved?: boolean
    known_outcomes?: unknown[]
  }
  granules?: ContextGranule[]
}

export interface EvidenceNode {
  node_id: string
  node_type?: string
  description?: string
  status?: string
  local_status?: string
  dependencies?: string[]
  metadata?: JsonRecord
}

export interface EvidenceEdge {
  from: string
  to: string
}

export interface EvidenceGraph {
  nodes?: EvidenceNode[]
  edges?: EvidenceEdge[]
  blocking_nodes?: string[]
}

export interface VerificationRoute {
  applicable?: boolean
  status?: string
  contradiction?: boolean
  reason?: string
  coverage?: number
}

export interface VerificationAssessment {
  status?: string
  acceptance_authorized?: boolean
  common_checks?: JsonRecord
  routes?: Record<string, VerificationRoute>
  successful_routes?: string[]
  contradictory_routes?: string[]
  unresolved_common_checks?: string[]
}

export interface ReasoningResult {
  api_version?: string
  status?: string
  candidate?: unknown
  version?: string
  model_sha256?: string
  observed_context?: JsonRecord
  missing_fields?: string[]
  compatible_contexts?: JsonRecord[]
  possible_outcomes?: unknown[]
  refinement?: Refinement
  evidence_graph?: EvidenceGraph
  multi_route_verification?: VerificationAssessment
  verification_gate?: JsonRecord
  runtime_evidence?: {
    status?: string
    coverage?: number
    observations?: unknown[]
    disagreements?: number
  }
}

export interface TemporalComparison {
  status?: string
  before?: ReasoningResult | null
  after?: ReasoningResult | null
  outcome_changed?: boolean | null
  temporal_reducts?: unknown
  model_removed_questions?: string[]
  model_emerged_questions?: string[]
  operational_question_elimination?: boolean
  model_sha256?: string
}
