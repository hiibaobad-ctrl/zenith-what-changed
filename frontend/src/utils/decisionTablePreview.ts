import type {
  ModelDraft,
  Scalar,
  DecisionCell,
  DecisionOutcome
} from '../types/modelBuilder'

import {
  validateDraft,
  scalarKey
} from './modelDraftValidation'

export function buildDecisionPreview(
  draft: ModelDraft
): DecisionCell[] {
  const issues = validateDraft(draft)

  if (issues.some(issue => issue.severity === 'error')) {
    return []
  }

  let contexts: Record<string, Scalar>[] = [{}]

  for (const [name, values] of Object.entries(draft.attributes)) {
    contexts = contexts.flatMap(context =>
      values.map(value => ({
        ...context,
        [name]: value
      }))
    )
  }

  return draft.versions.flatMap(version =>
    contexts.map(context => {
      const matching = draft.assertions.filter(assertion =>
        assertion.version === version &&
        Object.entries(assertion.conditions).every(
          ([name, value]) =>
            Object.hasOwn(context, name) &&
            scalarKey(context[name]) === scalarKey(value)
        )
      )

      const supported = matching.some(
        a => a.outcome === 'SUPPORTED'
      )

      const unsupported = matching.some(
        a => a.outcome === 'UNSUPPORTED'
      )

      let outcome: DecisionOutcome = 'UNKNOWN'

      if (supported && unsupported) {
        outcome = 'CONFLICT'
      } else if (supported) {
        outcome = 'SUPPORTED'
      } else if (unsupported) {
        outcome = 'UNSUPPORTED'
      }

      return {
        version,
        context,
        outcome,
        assertionIds: matching.map(a => a.assertion_id)
      }
    })
  )
}
