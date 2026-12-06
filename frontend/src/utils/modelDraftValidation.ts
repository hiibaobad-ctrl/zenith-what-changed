import type {
  ModelDraft,
  Scalar,
  ValidationIssue
} from '../types/modelBuilder'

export const MODEL_LIMITS = {
  attributes: 8,
  contexts: 256,
  versions: 8
} as const

export function isScalar(value: unknown): value is Scalar {
  return typeof value === 'string' ||
    typeof value === 'boolean' ||
    (
      typeof value === 'number' &&
      Number.isFinite(value)
    )
}

export function scalarKey(value: Scalar): string {
  return typeof value + ':' + JSON.stringify(value)
}

export function contextCount(draft: ModelDraft): number {
  return Object.values(draft.attributes)
    .reduce((total, values) => total * values.length, 1)
}

export function validateDraft(
  draft: ModelDraft
): ValidationIssue[] {
  const issues: ValidationIssue[] = []

  function add(
    code: string,
    path: string,
    message: string,
    severity: 'error' | 'warning' = 'error'
  ) {
    issues.push({ code, path, message, severity })
  }

  for (const field of ['domain', 'claim_id', 'claim'] as const) {
    if (!draft[field].trim()) {
      add('REQUIRED_FIELD', field, field + ' is required.')
    }
  }

  const attributes = Object.entries(draft.attributes)

  if (attributes.length > MODEL_LIMITS.attributes) {
    add('ATTRIBUTE_LIMIT', 'attributes',
      'Too many contextual attributes.')
  }

  for (const [name, values] of attributes) {
    const path = 'attributes.' + name

    if (!name.trim()) {
      add('EMPTY_ATTRIBUTE', path,
        'Attribute name cannot be empty.')
    }

    if (!Array.isArray(values) || values.length === 0) {
      add('EMPTY_DOMAIN', path,
        'Declare at least one admissible value.')
      continue
    }

    if (values.some(value => !isScalar(value))) {
      add('INVALID_SCALAR', path,
        'Admissible values must be scalar.')
      continue
    }

    if (new Set(values.map(scalarKey)).size !== values.length) {
      add('DUPLICATE_VALUE', path,
        'Duplicate admissible values.')
    }
  }

  if (contextCount(draft) > MODEL_LIMITS.contexts) {
    add('CONTEXT_LIMIT', 'attributes',
      'Decision space exceeds 256 contexts.')
  }

  if (
    draft.versions.length === 0 ||
    draft.versions.length > MODEL_LIMITS.versions
  ) {
    add('VERSION_LIMIT', 'versions',
      'Declare between 1 and 8 versions.')
  }

  if (draft.versions.some(v => !v.trim())) {
    add('EMPTY_VERSION', 'versions',
      'Version names cannot be empty.')
  }

  if (new Set(draft.versions).size !== draft.versions.length) {
    add('DUPLICATE_VERSION', 'versions',
      'Version names must be unique.')
  }

  const sources = new Map(
    draft.sources.map(source => [source.source_id, source])
  )

  if (sources.size !== draft.sources.length) {
    add('DUPLICATE_SOURCE', 'sources',
      'Source identifiers must be unique.')
  }

  for (const source of draft.sources) {
    if (!source.source_id.trim() || !source.text.trim()) {
      add('INVALID_SOURCE', 'sources',
        'Each source requires an identifier and original text.')
    }
  }

  const assertionIds = new Set<string>()

  draft.assertions.forEach((assertion, index) => {
    const path = 'assertions.' + index

    if (
      !assertion.assertion_id.trim() ||
      assertionIds.has(assertion.assertion_id)
    ) {
      add('INVALID_ASSERTION_ID', path,
        'Assertion identifiers must be nonempty and unique.')
    }

    assertionIds.add(assertion.assertion_id)

    if (!draft.versions.includes(assertion.version)) {
      add('UNKNOWN_VERSION', path,
        'Assertion references an undeclared version.')
    }

    if (
      assertion.outcome !== 'SUPPORTED' &&
      assertion.outcome !== 'UNSUPPORTED'
    ) {
      add('INVALID_OUTCOME', path,
        'Invalid assertion outcome.')
    }

    for (const [name, value] of Object.entries(assertion.conditions)) {
      const allowed = Object.hasOwn(draft.attributes, name)
        ? draft.attributes[name]
        : undefined

      if (!allowed) {
        add('UNKNOWN_ATTRIBUTE', path,
          'Undeclared contextual attribute: ' + name)
      } else if (
        !isScalar(value) ||
        !allowed.some(v => scalarKey(v) === scalarKey(value))
      ) {
        add('INVALID_CONDITION', path,
          'Invalid condition value for ' + name)
      }
    }

    const source = sources.get(assertion.source_id)

    if (!source) {
      add('UNKNOWN_SOURCE', path,
        'Referenced source does not exist.')
    } else if (
      !assertion.quote.trim() ||
      !source.text.includes(assertion.quote)
    ) {
      add('QUOTE_MISMATCH', path,
        'Quotation must occur exactly in the original source.')
    }
  })

  if (draft.assertions.length === 0) {
    add('NO_ASSERTIONS', 'assertions',
      'No evidence assertions. Outcomes remain unknown.',
      'warning')
  }

  return issues
}
