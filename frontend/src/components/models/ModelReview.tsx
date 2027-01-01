import { knowledgeStatus } from '../../utils/knowledgeI18n'
import { useSessionState } from '../../hooks/useSessionState'
import { compareCompiledModel } from '../../utils/modelAgreement'
import { buildDecisionPreview } from '../../utils/decisionTablePreview'
import AssertionEditor from './AssertionEditor'
import DecisionTablePreview from './DecisionTablePreview'
import type {
  EvidenceAssertion,
  EvidenceSource,
  ModelDraft
} from '../../types/modelBuilder'
import { validateDraft } from '../../utils/modelDraftValidation'
import DimensionEditor from './DimensionEditor'
import type { Scalar } from '../../types/modelBuilder'
import { isScalar } from '../../utils/modelDraftValidation'
import { useState } from 'react'
import { studioApi } from '../../services/api'

type Obj = Record<string, unknown>

interface Props {
  zh: boolean
  input: Obj
  proposal: Obj | null
  onConstructed: (result: Obj) => void
  onBack: () => void
}

export default function ModelReview({
  zh, input, proposal, onConstructed, onBack
}: Props) {
  const t = (en: string, cn: string) => zh ? cn : en

  const normalized = proposal?.normalized_proposal as
    Obj | undefined

  const draftKey = 'zenith.v10.draft.' +
    String(proposal?.normalized_proposal_sha256 ?? 'manual') + '.' +

    String(input.claim_id ?? 'unspecified')

  const [attributes, setAttributes] = useSessionState(
    draftKey + '.attributes',
    JSON.stringify(normalized?.attributes ?? proposal?.proposed_attributes ?? {}, null, 2)
  )

  const [versions, setVersions] = useSessionState(
    draftKey + '.versions',
    JSON.stringify(normalized?.versions ?? proposal?.proposed_versions ?? [], null, 2)
  )

  const [assertions, setAssertions] = useSessionState(
    draftKey + '.assertions',
    JSON.stringify(normalized?.assertions ?? proposal?.proposed_assertions ?? [], null, 2)
  )

  const [confirmed, setConfirmed] = useState(false)
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')
  const [result, setResult] = useState<unknown>(null)

  let visualAttributes: Record<string, Scalar[]> | null = null
  let visualVersions: string[] | null = null

  try {
    const a = JSON.parse(attributes)
    const v = JSON.parse(versions)

    if (
      a && typeof a === 'object' &&
      !Array.isArray(a) &&
      Object.values(a).every(
        x => Array.isArray(x) && x.every(isScalar)
      )
    ) {
      visualAttributes = a
    }

    if (
      Array.isArray(v) &&
      v.every(x => typeof x === 'string')
    ) {
      visualVersions = v
    }
  } catch {
    // Invalid advanced JSON remains editable.
  }

  const visualSources: EvidenceSource[] =
    Array.isArray(input.sources)
      ? input.sources.filter(source =>
          source &&
          typeof source.source_id === 'string' &&
          typeof source.reference === 'string' &&
          typeof source.text === 'string'
        )
      : []

  let visualAssertions: EvidenceAssertion[] | null = null

  try {
    const rows = JSON.parse(assertions)

    if (Array.isArray(rows) && rows.every(a =>
      a && typeof a === 'object' &&
      typeof a.assertion_id === 'string' &&
      typeof a.version === 'string' &&
      typeof a.source_id === 'string' &&
      typeof a.quote === 'string' &&
      (a.outcome === 'SUPPORTED' ||
       a.outcome === 'UNSUPPORTED') &&
      a.conditions &&
      typeof a.conditions === 'object' &&
      !Array.isArray(a.conditions) &&
      Object.values(a.conditions).every(isScalar)
    )) {
      visualAssertions = rows
    }
  } catch {
    // Invalid advanced JSON remains editable.
  }

  const draft: ModelDraft | null =
    visualAttributes !== null &&
    visualVersions !== null &&
    visualAssertions !== null
      ? {
          domain: String(input.domain ?? ''),
          claim_id: String(input.claim_id ?? ''),
          claim: String(input.claim ?? ''),
          attributes: visualAttributes,
          versions: visualVersions,
          sources: visualSources,
          assertions: visualAssertions
        }
      : null

  const unusedDimensions =
    visualAttributes && visualAssertions
      ? Object.keys(visualAttributes).filter(
          key => !visualAssertions.some(
            assertion => Object.hasOwn(assertion.conditions, key)
          )
        )
      : []

  const structuralErrors = draft
    ? validateDraft(draft).filter(
        issue => issue.severity === 'error'
      )
    : []

  const draftReady =
    draft !== null && structuralErrors.length === 0

  async function construct() {
    if (!confirmed || busy || !draftReady) return

    setBusy(true)
    setError('')
    setResult(null)

    try {
      const a = JSON.parse(attributes)
      const v = JSON.parse(versions)
      const r = JSON.parse(assertions)

      if (!a || typeof a !== 'object' || Array.isArray(a)) {
        throw new Error('Attributes must be a JSON object.')
      }

      if (!Array.isArray(v) || !Array.isArray(r)) {
        throw new Error('Versions and assertions must be arrays.')
      }

      const response = await studioApi.construct({
        ...input,
        attributes: a,
        versions: v,
        assertions: r
      })

      setResult(response)

      if (!response || typeof response !== 'object') {
        throw new Error('Invalid construction response.')
      }

      const record = response as Obj

      if (!record.model || typeof record.model !== 'object') {
        throw new Error(String(
          record.reason || record.error ||
          record.status || 'Construction unsuccessful'
        ))
      }

      const agreement = draft
        ? compareCompiledModel(
            buildDecisionPreview(draft),
            record.model as Obj
          )
        : null

      onConstructed({
        ...record,
        frontend_preview_agreement: agreement
      })
    } catch (err) {
      setError(err instanceof Error ? err.message : String(err))
    } finally {
      setBusy(false)
    }
  }

  return (
    <section>
      <div className="studio-kicker">
        02 / HUMAN MODEL REVIEW
      </div>

      <h2>{t('Review the knowledge model', '审查知识模型')}</h2>

      <p className="studio-muted">
        {String(input.claim ?? '')}
      </p>

      <details open>
        <summary>{t('Original evidence', '原始证据')}</summary>
        <pre>{JSON.stringify(input.sources, null, 2)}</pre>
      </details>

      {proposal && (
        <section className="proposal-audit">
          <div className="studio-kicker">
            {t('AI PROPOSAL AUDIT', 'AI草案审计')}
          </div>

          <h3>{t(
            'Inspect before accepting',
            '接受前进行检查'
          )}</h3>

          <div className="vmb-stats">
            <div>
              <small>{t('AI model', 'AI模型')}</small>
              <strong>{String(proposal.provider_model ?? '—')}</strong>
            </div>

            <div>
              <small>{t('Original rows', '原始决策行')}</small>
              <strong>{String(proposal.decision_row_count ?? '—')}</strong>
            </div>

            <div>
              <small>{t('Unused dimensions', '未引用维度')}</small>
              <strong>{unusedDimensions.length}</strong>
            </div>
          </div>

          <details>
            <summary>{t(
              'Normalization report',
              '归一化报告'
            )}</summary>
            <pre>{JSON.stringify(
              proposal.normalization_report ?? null,
              null,
              2
            )}</pre>
          </details>

          <details>
            <summary>{t(
              'Original AI response',
              '原始AI响应'
            )}</summary>
            <pre>{JSON.stringify(proposal, null, 2)}</pre>
          </details>
        </section>
      )}

      {unusedDimensions.length > 0 && (
        <section className="dimension-warning">
          <strong>{t(
            'Contextual schema requires attention',
            '上下文结构需要审查'
          )}</strong>

          <p>{t(
            'These dimensions are not referenced by any assertion. They may unnecessarily expand the decision space. Review their meaning before removing them.',
            '以下维度未被任何断言引用，可能导致决策空间不必要地扩展。删除前请审查其含义。'
          )}</p>

          <div className="dimension-warning-tags">
            {unusedDimensions.map(key => (
              <span key={key}>{key}</span>
            ))}
          </div>
        </section>
      )}

      <fieldset disabled={busy}>

        {visualAttributes !== null &&
         visualVersions !== null ? (
          <DimensionEditor
            zh={zh}
            attributes={visualAttributes}
            versions={visualVersions}
            onAttributes={next => {
              setAttributes(JSON.stringify(next, null, 2))
              setConfirmed(false)
            }}
            onVersions={next => {
              setVersions(JSON.stringify(next, null, 2))
              setConfirmed(false)
            }}
          />
        ) : (
          <div className="studio-error">
            {t("Repair invalid attributes or versions", "修复无效属性或版本")}
            in the advanced JSON editor.
          </div>
        )}

        <details>
          <summary>
            {t('Advanced dimension JSON', '高级维度 JSON')}
          </summary>

        <label>
          {t('Contextual attributes', '上下文属性')}
          <textarea
            rows={6}
            value={attributes}
            onChange={e => {
              setAttributes(e.target.value)
              setConfirmed(false)
            }}
          />
        </label>

        <label>
          {t('Temporal versions', '时间版本')}
          <textarea
            rows={4}
            value={versions}
            onChange={e => {
              setVersions(e.target.value)
              setConfirmed(false)
            }}
          />
        </label>

        </details>

        {visualAttributes !== null &&
         visualVersions !== null &&
         visualAssertions !== null ? (
          <AssertionEditor
            zh={zh}
            attributes={visualAttributes}
            versions={visualVersions}
            sources={visualSources}
            assertions={visualAssertions}
            onChange={next => {
              setAssertions(JSON.stringify(next, null, 2))
              setConfirmed(false)
              setResult(null)
            }}
          />
        ) : (
          <div className="studio-error">
            {t("Repair invalid data in the advanced JSON editor.", "请在高级JSON编辑器中修复无效数据。")}
          </div>
        )}

        <details>
          <summary>
            {t('Advanced assertion JSON', '高级断言 JSON')}
          </summary>

        <label>
          {t('Evidence-bound assertions', '证据绑定断言')}
          <textarea
            rows={14}
            value={assertions}
            onChange={e => {
              setAssertions(e.target.value)
              setConfirmed(false)
            }}
          />
        </label>

        </details>

        {draft && (
          <DecisionTablePreview zh={zh} draft={draft}/>
        )}

        <div className="studio-notice">
          {t(
            'Each condition must use one declared value. Quotations must appear exactly in the supplied evidence. Missing evidence must remain unknown.',
            '每个条件必须使用一个已声明的属性值。引文必须与原始证据完全一致。缺失证据应保持未知。'
          )}
        </div>

        <label className="studio-confirm">
          <input
            type="checkbox"
            checked={confirmed}
            onChange={e => setConfirmed(e.target.checked)}
          />
          {t(
            'I have reviewed the attributes, versions, assertions and source quotations.',
            '我已审查属性、版本、断言和原始引文。'
          )}
        </label>

        <div className="studio-actions">
          <button
            type="button"
            className="studio-secondary"
            onClick={onBack}
          >
            {t('Back to sources', '返回证据')}
          </button>

          <button
            type="button"
            className="studio-primary"
            disabled={!confirmed || busy || !draftReady}
            onClick={construct}
          >
            {busy
              ? t('Constructing…', '正在构建…')
              : t('Construct reviewed model', '构建已审查模型')}
          </button>
        </div>
      </fieldset>

      {error && (
        <div className="studio-error" role="alert">
          {knowledgeStatus(error, zh)}
        </div>
      )}

      {result !== null && (
        <details>
          <summary>{t('Compiler response', '编译器响应')}</summary>
          <pre>{JSON.stringify(result, null, 2)}</pre>
        </details>
      )}
    </section>
  )
}
