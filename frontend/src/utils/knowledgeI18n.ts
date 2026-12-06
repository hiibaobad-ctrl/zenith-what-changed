const statusZH: Record<string, string> = {
  SUPPORTED: '支持',
  UNSUPPORTED: '不支持',
  UNKNOWN: '未知',
  CONFLICT: '冲突',
  ASK: '需要补充信息',
  PASS: '通过',
  FAIL: '未通过',
  INCOMPLETE: '未完成',
  COMPLETE: '完整',
  PENDING: '待处理',
  MEASURED: '已测量',
  NOT_ESTABLISHED: '尚未确立',
  DISAPPEARED: '已消失',
  EMERGED: '新出现',
  UNCHANGED: '保持不变',
  INCLUDED: '已包含',
  NOT_RECORDED: '未记录',
  MATCH: '一致',
  MISMATCH: '不一致',
  CONTRADICTION: '存在矛盾',
  DECISION_PRESERVING: '保持决策一致性',
  REFINEMENT_REQUIRED: '需要细化',
  MODEL_SUPPORTED_CANDIDATE: '模型支持的候选结论',
  MODEL_UNSUPPORTED_CANDIDATE: '模型不支持的候选结论',
  MODEL_COMPARISON: '模型比较',
  MODEL_RETRIEVED: '已恢复知识模型',
  MODEL_REGISTERED: '知识模型已注册',
  STRUCTURE_VALID: '结构验证通过',
  MODEL_PROPOSAL_CONSTRUCTED: '知识模型已构建',
  UNIFORM_MODELED_CONTEXTS: '建模上下文均匀加权',
  IMPORTED_MODEL_STRUCTURE_ONLY: '仅基于导入模型结构',
  COMMON_AND_ALTERNATIVE_AND_NO_CONTRADICTION:
    '公共检查通过、至少一条替代验证路径通过且不存在矛盾',
  NOT_ESTABLISHED_BY_EXPORT: '导出不能确立真实性',
  true: '是',
  false: '否'
}

export function knowledgeStatus(
  value: unknown,
  zh: boolean
): string {
  if (value == null) {
    return zh ? '未报告' : 'Not reported'
  }

  if (typeof value === 'object') {
    return JSON.stringify(value)
  }

  const raw = String(value)

  return zh ? statusZH[raw] ?? raw : raw
}
