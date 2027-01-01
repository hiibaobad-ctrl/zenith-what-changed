type Obj = Record<string, unknown>

export type GraphKind =
  | 'claim'
  | 'source'
  | 'assertion'
  | 'context'
  | 'decision'
  | 'version'
  | 'proposal'
  | 'review'
  | 'granule'
  | 'evolution'
  | 'reduct'
  | 'verification'
  | 'registry'

export interface GraphNode {
  id: string
  kind: GraphKind
  label: string
  status?: string
  data: Obj
}

export interface GraphEdge {
  id: string
  source: string
  target: string
  relation: string
}

export interface KnowledgeGraph {
  nodes: GraphNode[]
  edges: GraphEdge[]
  diagnostics: string[]
}

function obj(value: unknown): Obj {
  return value && typeof value === 'object' &&
    !Array.isArray(value) ? value as Obj : {}
}

function rows(value: unknown): Obj[] {
  return Array.isArray(value) ? value.map(obj) : []
}

function stable(value: Obj): string {
  return JSON.stringify(
    Object.entries(value).sort(([a], [b]) =>
      a.localeCompare(b)
    )
  )
}

function contextLabel(context: Obj): string {
  return Object.entries(context)
    .map(([key, value]) => `${key}: ${String(value)}`)
    .join(' · ') || 'All contexts'
}

export function buildKnowledgeGraph(
  model: Obj,
  provenance: Obj,
  analysis: Obj | null,
  comparison: Obj | null,
  registration: Obj | null,
  retrieval: Obj | null = null
): KnowledgeGraph {

  const nodes = new Map<string, GraphNode>()
  const edges = new Map<string, GraphEdge>()
  const diagnostics: string[] = []

  function node(
    id: string,
    kind: GraphKind,
    label: string,
    data: Obj,
    status?: string
  ) {
    nodes.set(id, { id, kind, label, data, status })
    return id
  }

  function edge(
    source: string,
    target: string,
    relation: string
  ) {
    if (!nodes.has(source) || !nodes.has(target)) {
      diagnostics.push(
        `Unresolved relationship: ${source} ${relation} ${target}`
      )
      return
    }

    const id = JSON.stringify([source, relation, target])

    edges.set(id, {
      id, source, target, relation
    })
  }

  const claim = node(
    'claim',
    'claim',
    String(model.claim ?? 'Knowledge claim'),
    {
      claim_id: model.claim_id,
      domain: model.domain,
      claim: model.claim
    }
  )

  const references = obj(model.sources)
  const manifest = obj(model.evidence_manifest)

  const request = obj(provenance.original_request)
  const originalSources = rows(request.sources)

  const restoredSources = rows(
    obj(retrieval?.evidence_snapshot_report).sources
  )

  for (const [id, reference] of Object.entries(references)) {

    const original = originalSources.find(
      source => source.source_id === id
    )

    const restored = restoredSources.find(
      source => source.source_id === id
    )

    node(
      `source:${id}`,
      'source',
      id,
      {
        source_id: id,
        reference,
        sha256: manifest[id] ?? null,
        original_text: restored?.integrity === 'PASS'
          ? restored.text ?? null
          : original?.text ?? null,
        source_origin: restored?.integrity === 'PASS'
          ? 'PERSISTENT_EVIDENCE_SNAPSHOT'
          : typeof original?.text === 'string'
            ? 'ORIGINAL_INVESTIGATION_INPUT'
            : 'NOT_AVAILABLE',
        restored_snapshot: restored ?? null,
        authentication: 'NOT_ESTABLISHED'
      }
    )

    edge(`source:${id}`, claim, 'REFERENCED_BY')
  }

  for (const assertion of rows(model.assertion_evidence)) {

    const id = `assertion:${String(assertion.assertion_id)}`

    node(
      id,
      'assertion',
      String(assertion.assertion_id),
      assertion,
      String(assertion.semantic_support ?? 'NOT_ESTABLISHED')
    )

    edge(
      `source:${String(assertion.source_id)}`,
      id,
      'QUOTED_IN'
    )
  }

  for (const context of rows(model.admissible)) {
    const id = `context:${stable(context)}`

    node(
      id,
      'context',
      contextLabel(context),
      context
    )

    edge(claim, id, 'HAS_CONTEXT')
  }

  const attributes = Object.keys(obj(model.attributes))
  const versions = obj(model.versions)

  for (const [version, decisions] of Object.entries(versions)) {

    const versionId = `version:${version}`

    node(
      versionId,
      'version',
      version,
      {
        version,
        decision_count: rows(decisions).length
      }
    )

    edge(claim, versionId, 'HAS_VERSION')

    for (const decision of rows(decisions)) {

      const context = Object.fromEntries(
        attributes.map(key => [key, decision[key]])
      )

      const contextId = `context:${stable(context)}`

      const id = `decision:${JSON.stringify([
        version, stable(context)
      ])}`

      node(
        id,
        'decision',
        String(decision.outcome),
        {
          version,
          context,
          outcome: decision.outcome
        },
        String(decision.outcome)
      )

      edge(versionId, id, 'CONTAINS_DECISION')
      edge(contextId, id, 'CONTEXT_OF')
    }
  }

  for (const binding of rows(model.row_evidence_bindings)) {

    const id = `decision:${JSON.stringify([
      binding.version,
      stable(obj(binding.context))
    ])}`

    const assertionIds = Array.isArray(binding.assertion_ids)
      ? binding.assertion_ids
      : []

    for (const assertionId of assertionIds) {

      edge(
        `assertion:${String(assertionId)}`,
        id,
        'EVIDENCE_BINDING'
      )
    }
  }

  if (provenance.original_ai_response) {

    const proposal = obj(provenance.original_ai_response)

    node(
      'proposal',
      'proposal',
      String(provenance.ai_model ?? 'AI proposal'),
      proposal,
      String(proposal.status ?? 'UNKNOWN')
    )

    for (const id of Object.keys(references)) {
      edge(`source:${id}`, 'proposal', 'PROPOSAL_INPUT')
    }

    if (provenance.review_delta) {

      node(
        'review',
        'review',
        'Human model review',
        obj(provenance.review_delta)
      )

      edge('proposal', 'review', 'REVIEWED_BY')
      edge('review', claim, 'COMPILED_INTO')

    } else {
      edge('proposal', claim, 'PROPOSED_MODEL')
    }
  }

  if (analysis) {

    node(
      'granulation',
      'granule',
      'Contextual granulation',
      obj(analysis.refinement),
      String(analysis.status ?? 'UNKNOWN')
    )

    edge(
      `version:${String(analysis.version)}`,
      'granulation',
      'ANALYZED_BY'
    )

    for (const context of rows(analysis.compatible_contexts)) {

      const facts = Object.fromEntries(
        attributes.map(key => [key, context[key]])
      )

      edge(
        'granulation',
        `context:${stable(facts)}`,
        'COMPATIBLE_CONTEXT'
      )
    }

    if (analysis.multi_route_verification) {

      const verification = obj(
        analysis.multi_route_verification
      )

      node(
        'verification',
        'verification',
        'AMREV verification',
        verification,
        String(verification.status ?? 'UNKNOWN')
      )

      edge(
        'granulation',
        'verification',
        'ASSESSED_BY'
      )

      for (const [name, value] of Object.entries(
        obj(verification.common_checks)
      )) {

        const id = `verification:check:${name}`

        node(
          id,
          'verification',
          name,
          { check: name, result: value },
          String(value)
        )

        edge('verification', id, 'REQUIRES_CHECK')
      }

      for (const [name, value] of Object.entries(
        obj(verification.routes)
      )) {

        const route = obj(value)
        const id = `verification:route:${name}`

        node(
          id,
          'verification',
          name,
          route,
          String(route.status ?? 'UNKNOWN')
        )

        edge('verification', id, 'HAS_ROUTE')
      }
    }
  }

  if (comparison) {

    const dna = obj(comparison.knowledge_dna)

    if (Object.keys(dna).length) {

      node(
        'evolution',
        'evolution',
        'Knowledge DNA',
        dna,
        String(comparison.knowledge_dna_status ?? 'UNKNOWN')
      )

      edge(
        `version:${String(dna.before_version)}`,
        'evolution',
        'BEFORE_STATE'
      )

      edge(
        'evolution',
        `version:${String(dna.after_version)}`,
        'AFTER_STATE'
      )

      for (const change of rows(
        obj(dna.global).changed_contexts
      )) {

        const context = obj(change.context)

        const before = `decision:${JSON.stringify([
          dna.before_version, stable(context)
        ])}`

        const after = `decision:${JSON.stringify([
          dna.after_version, stable(context)
        ])}`

        edge(before, after, 'DECISION_CHANGED')
      }
    }

    if (comparison.temporal_reducts) {

      node(
        'reducts',
        'reduct',
        'Temporal rough-set analysis',
        obj(comparison.temporal_reducts)
      )

      edge(claim, 'reducts', 'HAS_REDUCT_ANALYSIS')
    }
  }

  const persistentRecord = retrieval ?? registration

  if (persistentRecord) {

    node(
      'registry',
      'registry',
      'Persistent knowledge registry',
      persistentRecord,
      String(persistentRecord.status ?? 'UNKNOWN')
    )

    edge(
      claim,
      'registry',
      retrieval ? 'RETRIEVAL_RECORD' : 'REGISTRATION_RECORD'
    )

    for (const source of restoredSources) {
      if (source.integrity === 'PASS') {
        edge(
          'registry',
          `source:${String(source.source_id)}`,
          'RESTORED_EVIDENCE'
        )
      }
    }
  }

  return {
    nodes: Array.from(nodes.values()),
    edges: Array.from(edges.values()),
    diagnostics
  }
}
