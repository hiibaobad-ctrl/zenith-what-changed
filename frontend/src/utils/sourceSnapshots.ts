type Obj = Record<string, unknown>

export interface SourceSnapshot {
  source_id: string
  reference: string
  text: string
}

function obj(value: unknown): Obj {
  return value && typeof value === 'object' &&
    !Array.isArray(value) ? value as Obj : {}
}

export async function prepareSourceSnapshots(
  model: Obj,
  provenance: Obj
): Promise<SourceSnapshot[]> {

  const manifest = obj(model.evidence_manifest)
  const references = obj(model.sources)
  const expectedIds = Object.keys(manifest)

  if (!expectedIds.length) {
    if (
      Array.isArray(model.assertion_evidence) &&
      model.assertion_evidence.length
    ) {
      throw new Error('Evidence-bound model has no source manifest.')
    }

    return []
  }

  if (
    expectedIds.length !== Object.keys(references).length ||
    expectedIds.some(id => !Object.hasOwn(references, id))
  ) {
    throw new Error('Source references and manifest do not agree.')
  }

  const request = obj(provenance.original_request)

  const supplied = Array.isArray(request.sources)
    ? request.sources
    : []

  const snapshots = new Map<string, SourceSnapshot>()

  for (const item of supplied) {
    const source = obj(item)

    if (
      typeof source.source_id !== 'string' ||
      typeof source.text !== 'string'
    ) {
      throw new Error('Invalid original source snapshot.')
    }

    if (snapshots.has(source.source_id)) {
      throw new Error('Duplicate source ID: ' + source.source_id)
    }

    const reference = references[source.source_id]

    if (
      typeof reference !== 'string' ||
      source.reference !== reference
    ) {
      throw new Error(
        'Source reference mismatch: ' + source.source_id
      )
    }

    snapshots.set(source.source_id, {
      source_id: source.source_id,
      reference,
      text: source.text
    })
  }

  if (snapshots.size !== expectedIds.length) {
    throw new Error('Incomplete or unexpected source coverage.')
  }

  const result: SourceSnapshot[] = []

  for (const id of expectedIds) {
    const source = snapshots.get(id)

    if (!source) {
      throw new Error('Missing original source: ' + id)
    }

    const bytes = new TextEncoder().encode(source.text)

    const digest = await crypto.subtle.digest(
      'SHA-256', bytes
    )

    const actual = Array.from(new Uint8Array(digest))
      .map(byte => byte.toString(16).padStart(2, '0'))
      .join('')

    if (actual !== manifest[id]) {
      throw new Error('Source fingerprint mismatch: ' + id)
    }

    result.push(source)
  }

  return result
}
