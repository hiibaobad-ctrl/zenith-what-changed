type Obj = Record<string, unknown>

export function isExecutionBlocked(
  record: Obj | null | undefined
): boolean {
  return record?.status === 'EVIDENCE_EXECUTION_BLOCKED' ||
    record?.reasoning_executed === false
}

export function executionGateStatus(
  record: Obj | null | undefined
): string {
  const gate = record?.evidence_execution_gate

  if (typeof gate === 'string') return gate

  if (
    gate &&
    typeof gate === 'object' &&
    !Array.isArray(gate)
  ) {
    const status = (gate as Obj).status
    if (typeof status === 'string') return status
  }

  return 'NOT_REPORTED'
}
