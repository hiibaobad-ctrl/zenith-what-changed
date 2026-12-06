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

  const [attributes, setAttributes] = useState(
    JSON.stringify(proposal?.proposed_attributes ?? {}, null, 2)
  )

  const [versions, setVersions] = useState(
    JSON.stringify(proposal?.proposed_versions ?? [], null, 2)
  )

  const [assertions, setAssertions] = useState(
    JSON.stringify(proposal?.proposed_assertions ?? [], null, 2)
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

  async function construct() {
    if (!confirmed || busy) return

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

      onConstructed(record)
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
            Repair invalid attributes or versions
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
            disabled={!confirmed || busy}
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
          {error}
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
