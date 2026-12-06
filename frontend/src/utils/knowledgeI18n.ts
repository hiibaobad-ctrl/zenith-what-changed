const statusZH: Record<string, string> = {
  "Invalid construction response.": "无效的模型构建响应。",
  "Versions and assertions must be arrays.": "版本与断言必须为数组。",
  "Attributes must be a JSON object.": "属性必须为JSON对象。",
  "Maximum 8 versions.": "最多支持8个版本。",
  "Enter a unique version name.": "请输入唯一的版本名称。",
  "This value already exists.": "该属性值已存在。",
  "Invalid admissible value.": "无效的允许值。",
  "Enter true or false.": "请输入布尔值。",
  "Enter a number.": "请输入数值。",
  "Select a contextual attribute.": "请选择上下文属性。",
  "Maximum 8 attributes.": "最多支持8个属性。",
  "Invalid refinement value.": "无效的细化条件",
  "Construction unsuccessful": "知识模型构建未成功",
  "Proposal rejected": "知识草案被拒绝",
  "Model retrieval failed": "知识模型恢复失败",
  "Invalid ingestion response": "无效的知识提取响应",
  "Invalid backend response": "无效的后端响应",
  "evidential_completeness": "证据完备性",
  "contextual_applicability": "上下文适用性",
  "source_integrity": "来源完整性",
  "mathematical_validity": "数学有效性",
  "executable": "可执行",
  "structural": "结构",
  "semantic": "语义",
  "Version 2": "版本 2",
  "Version 1": "版本 1",
  "provident_fund": "住房公积金贷款",
  "commercial": "商业住房贷款",
  "software_export": "软件导出",
  "mobile": "移动端",
  "desktop": "桌面端",
  "platform": "平台",
  "PARTIAL": "部分完成",
  "CONSTRUCTED": "已构建",
  "VALID": "有效",
  "INVALID": "无效",
  "NOT_APPLICABLE": "不适用",
  "UNSUPPORTED_CLAIM": "暂不支持此类主张",
  "CLAIM_CONFIRMATION_REQUIRED": "需要确认知识主张",
  "AI_PROPOSAL_REVIEW_REQUIRED": "AI草案需要审查",
  "CATALOGUE_READY": "知识库已就绪",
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
