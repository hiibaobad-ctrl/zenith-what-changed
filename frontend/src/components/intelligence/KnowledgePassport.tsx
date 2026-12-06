import {
  isExecutionBlocked,
  executionGateStatus
} from '../../utils/evidenceExecution'
import { knowledgeStatus } from '../../utils/knowledgeI18n'
import { useState } from 'react'

type Obj = Record<string, unknown>

interface Props {
  latestExecution?: Obj | null
  provenance: Obj
  model: Obj
  analysis: Obj | null
  comparison: Obj | null
  registration: Obj | null
  retrieval: Obj | null
  zh: boolean
}

function obj(value: unknown): Obj {
  return value && typeof value === 'object'
    && !Array.isArray(value)
    ? value as Obj : {}
}

function arr(value: unknown): unknown[] {
  return Array.isArray(value) ? value : []
}

function show(value: unknown): string {
  if (value == null) return 'Not established'
  return typeof value === 'object'
    ? JSON.stringify(value) : String(value)
}

export default function KnowledgePassport({
  model, analysis, comparison, registration, retrieval,
  provenance, latestExecution = null, zh
}: Props) {
  const t = (en: string, cn: string) => zh ? cn : en
  const [expanded, setExpanded] = useState(false)
  const [message, setMessage] = useState('')

  const identity = retrieval?.model_id
    ?? registration?.model_id
    ?? analysis?.model_sha256
    ?? comparison?.model_sha256
    ?? null

  const analysisBlocked = isExecutionBlocked(analysis)
  const comparisonBlocked = isExecutionBlocked(comparison)

  const evidence = arr(model.assertion_evidence)
  const bindings = arr(model.row_evidence_bindings)

  const verification = obj(
    analysis?.multi_route_verification
  )

  const dna = obj(comparison?.knowledge_dna)

  const identities = [
    retrieval?.model_id,
    registration?.model_id,
    analysis?.model_sha256,
    comparison?.model_sha256
  ].filter(v => typeof v === 'string')

  const identityMismatch =
    new Set(identities).size > 1

  function createPassport() {
    return {
      passport_schema_version: '1.2',
      generated_at: new Date().toISOString(),
      application: 'ZENITH / What Changed?',
      export_origin: 'FRONTEND_INVESTIGATION_SNAPSHOT',
      identity: {
        model_id: identity,
        domain: model.domain,
        claim_id: model.claim_id,
        claim: model.claim,
        model_schema_version: model.schema_version,
        identity_consistency: identityMismatch
          ? 'MISMATCH'
          : identities.length > 1
            ? 'MATCH'
            : 'NOT_ESTABLISHED'
      },
      compiled_model: model,

      construction_provenance: provenance,
      evidence_provenance: {
        source_references: model.sources ?? null,
        source_fingerprints:
          model.evidence_manifest ?? null,
        assertion_evidence: evidence,
        row_evidence_bindings: bindings
      },
      contextual_reasoning: analysis,
      temporal_comparison: comparison,
      registry_response: registration,
      retrieval_response: retrieval,

      persistent_knowledge: {
        integrity_record_scope: 'HISTORICAL_REGISTRATION_OR_RETRIEVAL',
        model_id: identity,
        model_integrity:
          (retrieval ?? registration)?.model_integrity ?? null,
        evidence_integrity:
          (retrieval ?? registration)?.evidence_integrity ?? null,
        integrity_scope:
          (retrieval ?? registration)?.integrity_scope ?? null,
        evidence_snapshot_report:
          retrieval?.evidence_snapshot_report ?? null,
        restored_from_registry: retrieval !== null,
        construction_provenance_persisted: false
      },

      execution_provenance: {
        latest_execution_response: latestExecution,
        latest_execution_gate:
          latestExecution?.evidence_execution_gate ?? null,
        analysis_reasoning_executed:
          analysis?.reasoning_executed ?? null,
        comparison_reasoning_executed:
          comparison?.reasoning_executed ?? null,
        analysis_evidence_execution_gate:
          analysis?.evidence_execution_gate ?? null,
        comparison_evidence_execution_gate:
          comparison?.evidence_execution_gate ?? null,
        analysis_blocked: analysisBlocked,
        comparison_blocked: comparisonBlocked,
        analysis_registered_model_used:
          analysis?.registered_model_used ?? null,
        comparison_registered_model_used:
          comparison?.registered_model_used ?? null,
        analysis_model_id: analysis?.model_id ?? null,
        comparison_model_id: comparison?.model_id ?? null
      },
      verification: {
        contextual_verification:
          analysis?.multi_route_verification ?? null,
        temporal_acceptance_authorized:
          comparison?.acceptance_authorized ?? null,
        independent_acceptance_authorized:
          analysis?.independent_acceptance_authorized
            ?? null,
        source_authenticity: 'NOT_ESTABLISHED_BY_EXPORT'
      },
      limitations: [
        'This passport records an investigation snapshot.',
        'It is not an independent factual certification.',
        'Fingerprints do not establish source authenticity.',
        'Restored source documents are included when returned by the registry.',
        'Construction provenance is not independently persisted by this backend contract.',
        'Evidence integrity does not establish factual correctness.',
        'Missing analyses remain null.',
        'Re-execution requires a compatible backend.'
      ]
    }
  }

  function exportJSON() {
    try {
      const passport = createPassport()

      const blob = new Blob(
        [JSON.stringify(passport, null, 2)],
        { type: 'application/json' }
      )

      const url = URL.createObjectURL(blob)
      const link = document.createElement('a')

      link.href = url
      link.download =
        'zenith-knowledge-passport-' +
        String(identity ?? model.claim_id ?? 'draft')
          .slice(0, 16) +
        '.json'

      document.body.appendChild(link)
      link.click()
      link.remove()

      setTimeout(() => URL.revokeObjectURL(url), 1000)

      setMessage(t(
        'JSON export prepared.',
        'JSON导出已准备。'
      ))
    } catch (error) {
      setMessage(String(error))
    }
  }

  async function copyPassport() {
    try {
      await navigator.clipboard.writeText(
        JSON.stringify(createPassport(), null, 2)
      )
      setMessage(t(
        'Passport copied.',
        '知识护照已复制。'
      ))
    } catch (error) {
      setMessage(String(error))
    }
  }

  return (
    <section className="knowledge-passport">
      <div className="passport-header">
        <div>
          <div className="studio-kicker">
            {t("ZENITH / TRACEABLE KNOWLEDGE", "ZENITH / 可追溯知识")}
          </div>
          <h3>{t(
            'Knowledge Passport',
            '知识护照'
          )}</h3>
          <p>{t(
            'A portable record of the current investigation.',
            '当前知识调查的可移植记录。'
          )}</p>
        </div>
        <div className="passport-mark">Z / KP</div>
      </div>

      <div className="passport-body">
        <div className="passport-claim">
          <small>{t('Investigated claim', '调查声明')}</small>
          <h3>{show(model.claim)}</h3>
          <span>{knowledgeStatus(model.domain, zh)}</span>
        </div>

        <div className="passport-identity">
          <small>{t('Model identity', '模型身份')}</small>
          <code>{show(identity)}</code>
        </div>

        {identityMismatch && (
          <div className="studio-error">
            {t("Model identity mismatch across recorded responses.", "记录的响应之间存在模型身份不一致。")}
          </div>
        )}

        <div className="passport-metrics">
          {([
            [t("Versions", "版本"),
              Object.keys(obj(model.versions)).length],
            [t("Contextual dimensions", "上下文维度"),
              Object.keys(obj(model.attributes)).length],
            [t("Evidence assertions", "证据断言"), evidence.length],
            [t("Decision bindings", "决策绑定"), bindings.length]
          ] as [string, unknown][]).map(([label, value]) => (
            <article key={label}>
              <small>{label}</small>
              <strong>{show(value)}</strong>
            </article>
          ))}
        </div>

        <h4>{t(
          'Investigation record',
          '调查记录'
        )}</h4>

        {([
          [t("Compiled knowledge model", "已编译知识模型"),
            Object.keys(model).length > 0],
          [t("Evidence provenance", "证据溯源"), evidence.length > 0],
          [t("Contextual reasoning", "上下文推理"),
            analysis !== null && !analysisBlocked],
          [t("Temporal knowledge evolution", "时序知识演化"),
            comparison !== null && !comparisonBlocked],
          [t("Multi-route verification", "多路径验证"),
            Object.keys(verification).length > 0],
          [t("Registry identity", "注册身份"),
            typeof (retrieval ?? registration)?.model_id === 'string'],
          [t("Historical evidence restoration", "历史证据恢复"),
            retrieval?.evidence_integrity === 'PASS'],
          [t("Registered-model analysis", "注册模型分析"),
            analysis?.registered_model_used === true &&
            !analysisBlocked],
          [t("Registered-model comparison", "注册模型比较"),
            comparison?.registered_model_used === true &&
            !comparisonBlocked]
        ] as [string, boolean][]).map(([name, present]) => (
          <div className="passport-record" key={name}>
            <span>{name}</span>
            <strong>
              {present
                ? t('INCLUDED', '已包含')
                : t('NOT RECORDED', '未记录')}
            </strong>
          </div>
        ))}

        {(analysisBlocked || comparisonBlocked) && (
          <div className="execution-blocked">
            <h3>{t(
              'Blocked execution preserved',
              '已保留阻止执行记录'
            )}</h3>

            <p>{t(
              'A blocked request is not a completed reasoning result.',
              '被阻止的请求不代表已完成的推理结果。'
            )}</p>
          </div>
        )}

        <div className="passport-record">
          <span>{t('Analysis evidence gate', '分析证据门控')}</span>
          <strong>{executionGateStatus(analysis)}</strong>
        </div>

        <div className="passport-record">
          <span>{t('Comparison evidence gate', '比较证据门控')}</span>
          <strong>{executionGateStatus(comparison)}</strong>
        </div>

        <div className="passport-record">
          <span>{t(
            'Latest execution-time evidence gate',
            '最近一次执行时的证据门控'
          )}</span>
          <strong>{executionGateStatus(latestExecution)}</strong>
        </div>

        <h4>{t(
          'Scientific measurements',
          '科学测量'
        )}</h4>

        <div className="passport-record">
          <span>{t("Current model outcome", "当前模型结果")}</span>
          <strong>{analysisBlocked
            ? t('BLOCKED — no candidate', '已阻止 — 无候选结论')
            : knowledgeStatus(analysis?.candidate ?? analysis?.status, zh)}</strong>
        </div>

        <div className="passport-record">
          <span>{t("Knowledge DNA status", "知识DNA状态")}</span>
          <strong>{knowledgeStatus(comparison?.knowledge_dna_status, zh)}</strong>
        </div>

        <div className="passport-record">
          <span>{t("Verification status", "验证状态")}</span>
          <strong>{knowledgeStatus(verification.status, zh)}</strong>
        </div>

        <div className="passport-record">
          <span>{t("Evidence evolution", "证据演化")}</span>
          <strong>{knowledgeStatus(dna.evidence_evolution, zh)}</strong>
        </div>

        <div className="passport-record">
          <span>{t("Independent acceptance authorized", "独立接受授权")}</span>
          <strong>{knowledgeStatus(
              analysisBlocked || comparisonBlocked
                ? false
                : analysis?.independent_acceptance_authorized,
              zh
            )}</strong>
        </div>

        <div className="studio-notice">
          {t(
            'This passport preserves investigation data and its limitations. It does not certify factual correctness or source authenticity.',
            '本护照保留调查数据及其局限性，不认证事实正确性或来源真实性。'
          )}
        </div>

        <div className="studio-actions">
          <button
            type="button"
            className="studio-primary"
            disabled={identityMismatch}
            onClick={exportJSON}
          >
            {t('Export JSON passport', '导出JSON护照')}
          </button>

          <button
            type="button"
            className="studio-secondary"
            disabled={identityMismatch}
            onClick={() => void copyPassport()}
          >
            {t('Copy record', '复制记录')}
          </button>

          <button
            type="button"
            className="studio-secondary"
            onClick={() => setExpanded(v => !v)}
          >
            {expanded ? t('Hide data', '隐藏数据') : t('Inspect data', '查看数据')}
          </button>
        </div>

        {message && <p role="status">{message}</p>}

        {expanded && (
          <pre>{JSON.stringify(
            createPassport(), null, 2
          )}</pre>
        )}
      </div>
    </section>
  )
}
