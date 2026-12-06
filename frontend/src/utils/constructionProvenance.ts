type Obj = Record<string, unknown>

function obj(value: unknown): Obj {
  return value && typeof value === 'object' &&
    !Array.isArray(value) ? value as Obj : {}
}

function arr(value: unknown): unknown[] {
  return Array.isArray(value) ? value : []
}

function canonical(value: unknown): string {
  if (Array.isArray(value)) {
    return '[' + value.map(canonical).join(',') + ']'
  }

  if (value && typeof value === 'object') {
    const record = value as Obj
    return '{' + Object.keys(record).sort().map(
      key => JSON.stringify(key) + ':' + canonical(record[key])
    ).join(',') + '}'
  }

  return JSON.stringify(value) ?? 'null'
}

function assertionProjection(value: unknown) {
  const a = obj(value)

  return {
    assertion_id: a.assertion_id,
    version: a.version,
    conditions: a.conditions,
    outcome: a.outcome,
    source_id: a.source_id,
    quote: a.quote
  }
}

export function buildConstructionProvenance(
  input: Obj,
  proposal: Obj | null,
  constructed: Obj
): Obj {

  const model = obj(constructed.model)

  if (constructed.status === 'MODEL_RETRIEVED') {
    return {
      schema_version: '1.0',
      origin: 'REGISTRY_RETRIEVAL',
      construction_history: 'NOT_AVAILABLE',
      original_request: null,
      original_ai_response: null,
      review_delta: null
    }
  }

  const normalized = obj(proposal?.normalized_proposal)

  const originalAttributes = obj(
    normalized.attributes ?? proposal?.proposed_attributes
  )

  const reviewedAttributes = obj(model.attributes)

  const originalAssertions = arr(
    normalized.assertions ?? proposal?.proposed_assertions
  ).map(assertionProjection)

  const reviewedAssertions = arr(
    model.assertion_evidence
  ).map(assertionProjection)

  const removed = Object.keys(originalAttributes).filter(
    key => !Object.hasOwn(reviewedAttributes, key)
  )

  const added = Object.keys(reviewedAttributes).filter(
    key => !Object.hasOwn(originalAttributes, key)
  )

  const modified = Object.keys(originalAttributes).filter(
    key => Object.hasOwn(reviewedAttributes, key) &&
      canonical(originalAttributes[key]) !==
      canonical(reviewedAttributes[key])
  )

  const preserved = originalAssertions.filter(
    a => reviewedAssertions.some(
      b => canonical(a) === canonical(b)
    )
  )

  const originalRows = proposal?.decision_row_count ?? null

  const compiledRows = Object.values(
    obj(model.versions)
  ).reduce<number>((sum, rows) => sum + arr(rows).length, 0)

  return {
    schema_version: '1.0',

    origin: proposal
      ? 'AI_ASSISTED_HUMAN_REVIEW'
      : 'MANUAL_CONSTRUCTION',

    original_request: input,

    original_ai_response: proposal,

    ai_provider: proposal?.provider ?? null,

    ai_model: proposal?.provider_model ?? null,

    provider_response_sha256:
      proposal?.provider_response_sha256 ?? null,

    normalized_proposal_sha256:
      proposal?.normalized_proposal_sha256 ?? null,

    normalization_report:
      proposal?.normalization_report ?? null,

    original_model_sha256:
      proposal?.model_sha256 ?? null,

    reviewed_model_sha256:
      constructed.model_sha256 ?? null,

    review_delta: proposal ? {
      comparison_basis:
        'NORMALIZED_PROPOSAL_VS_COMPILED_MODEL',

      removed_dimensions: removed,

      added_dimensions: added,

      modified_dimensions: modified,

      original_assertion_count: originalAssertions.length,

      reviewed_assertion_count: reviewedAssertions.length,

      unchanged_assertion_count: preserved.length,

      original_decision_rows: originalRows,

      reviewed_decision_rows: compiledRows,

      decision_row_reduction:
        typeof originalRows === 'number' && originalRows > 0
          ? (originalRows - compiledRows) / originalRows
          : null,

      frontend_backend_agreement:
        constructed.frontend_preview_agreement ?? null,

      independent_review: 'NOT_ESTABLISHED',

      history_type: 'BEFORE_AFTER_COMPARISON'
    } : null,

    construction_status: constructed.status ?? null,

    structural_validation:
      constructed.structural_validation ?? null,

    limitations: [
      'Construction provenance is a frontend record.',
      'Review differences do not establish independent factual verification.',
      'Original provider response bytes may not be available.',
      'Individual editing actions are not timestamped.'
    ]
  }
}
