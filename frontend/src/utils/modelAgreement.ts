import type { DecisionCell } from '../types/modelBuilder'

type Obj = Record<string, unknown>

function object(value: unknown): Obj {
  return value &&
    typeof value === 'object' &&
    !Array.isArray(value)
      ? value as Obj
      : {}
}

function canonicalContext(context: Obj): string {
  return JSON.stringify(
    Object.keys(context)
      .sort()
      .map(key => [key, context[key]])
  )
}

function key(version: string, context: Obj): string {
  return JSON.stringify([
    version,
    canonicalContext(context)
  ])
}

export function compareCompiledModel(
  preview: DecisionCell[],
  model: Obj
) {
  const attributes = Object.keys(
    object(model.attributes)
  )

  const compiled = Object.entries(
    object(model.versions)
  ).flatMap(([version, values]) =>
    Array.isArray(values)
      ? values.map(value => {
          const row = object(value)

          const context = Object.fromEntries(
            attributes.map(name => [
              name, row[name]
            ])
          )

          return {
            version,
            context,
            outcome: row.outcome
          }
        })
      : []
  )

  const expected = new Map(
    preview.map(cell => [
      key(cell.version, cell.context),
      cell
    ])
  )

  const actual = new Map(
    compiled.map(cell => [
      key(cell.version, cell.context),
      cell
    ])
  )

  const differences: Obj[] = []

  if (expected.size !== preview.length) {
    differences.push({
      type: 'DUPLICATE_PREVIEW_CONTEXT'
    })
  }

  if (actual.size !== compiled.length) {
    differences.push({
      type: 'DUPLICATE_COMPILED_CONTEXT'
    })
  }

  let matched = 0

  for (const [id, cell] of expected) {
    const result = actual.get(id)

    if (!result) {
      differences.push({
        type: 'MISSING_COMPILED_ROW',
        ...cell
      })
    } else if (result.outcome !== cell.outcome) {
      differences.push({
        type: 'OUTCOME_MISMATCH',
        version: cell.version,
        context: cell.context,
        provisional: cell.outcome,
        compiled: result.outcome
      })
    } else {
      matched++
    }
  }

  for (const [id, cell] of actual) {
    if (!expected.has(id)) {
      differences.push({
        type: 'UNEXPECTED_COMPILED_ROW',
        ...cell
      })
    }
  }

  const bindings = Array.isArray(
    model.row_evidence_bindings
  ) ? model.row_evidence_bindings.map(object) : []

  const bindingMap = new Map(
    bindings.map(binding => [
      key(
        String(binding.version),
        object(binding.context)
      ),
      binding
    ])
  )

  let bindingMatches = 0

  for (const [id, cell] of expected) {
    const binding = bindingMap.get(id)

    if (!binding) {
      differences.push({
        type: 'MISSING_EVIDENCE_BINDING',
        version: cell.version,
        context: cell.context
      })
      continue
    }

    const expectedIds = [...cell.assertionIds].sort()

    const actualIds = Array.isArray(binding.assertion_ids)
      ? binding.assertion_ids.map(String).sort()
      : []

    if (
      JSON.stringify(expectedIds) ===
      JSON.stringify(actualIds)
    ) {
      bindingMatches++
    } else {
      differences.push({
        type: 'EVIDENCE_BINDING_MISMATCH',
        version: cell.version,
        context: cell.context,
        expected: expectedIds,
        actual: actualIds
      })
    }
  }

  return {
    status:
      differences.length === 0 && preview.length > 0
        ? 'AGREEMENT'
        : differences.length > 0
          ? 'DISAGREEMENT'
          : 'NOT_ESTABLISHED',
    previewRows: preview.length,
    compiledRows: compiled.length,
    matchedRows: matched,
    matchedBindings: bindingMatches,
    differences
  }
}
