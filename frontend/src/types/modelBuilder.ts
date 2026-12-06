export type Scalar = string | number | boolean

export type AssertionOutcome =
  | 'SUPPORTED'
  | 'UNSUPPORTED'

export type DecisionOutcome =
  | AssertionOutcome
  | 'UNKNOWN'
  | 'CONFLICT'

export interface EvidenceSource {
  source_id: string
  reference: string
  text: string
}

export interface EvidenceAssertion {
  assertion_id: string
  version: string
  conditions: Record<string, Scalar>
  outcome: AssertionOutcome
  source_id: string
  quote: string
}

export interface ModelDraft {
  domain: string
  claim_id: string
  claim: string
  attributes: Record<string, Scalar[]>
  versions: string[]
  sources: EvidenceSource[]
  assertions: EvidenceAssertion[]
}

export interface DecisionCell {
  version: string
  context: Record<string, Scalar>
  outcome: DecisionOutcome
  assertionIds: string[]
}

export interface ValidationIssue {
  code: string
  severity: 'error' | 'warning'
  path: string
  message: string
}
