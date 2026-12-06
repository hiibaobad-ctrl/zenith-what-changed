import { knowledgeStatus } from '../../utils/knowledgeI18n'
import { useState } from 'react'
import { modelApi } from '../../services/api'

type Obj = Record<string, unknown>

function obj(value: unknown): Obj {
  return value && typeof value === 'object' &&
    !Array.isArray(value) ? value as Obj : {}
}

function rows(value: unknown): Obj[] {
  return Array.isArray(value) ? value.map(obj) : []
}

function show(value: unknown): string {
  if (value === undefined || value === null) {
    return 'Not reported'
  }

  return typeof value === 'object'
    ? JSON.stringify(value)
    : String(value)
}

export default function BackendModelInspector({
  zh, response
}: {
  zh: boolean
  response: Obj
}) {
  const t = (en: string, cn: string) => zh ? cn : en

  const model = obj(response.model)
  const attributes = Object.keys(obj(model.attributes))
  const versions = obj(model.versions)
  const evidence = rows(model.assertion_evidence)
  const bindings = rows(model.row_evidence_bindings)
  const sources = obj(model.sources)
  const manifest = obj(model.evidence_manifest)

  const decisions = Object.entries(versions).flatMap(
    ([version, data]) =>
      rows(data).map(row => ({ version, row }))
  )

  const [tab, setTab] = useState('matrix')
  const [selected, setSelected] = useState(0)
  const [validation, setValidation] =
    useState<unknown>(null)
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')

  const cell = decisions[selected]

  const binding = cell
    ? bindings.find(b =>
        b.version === cell.version &&
        attributes.every(name =>
          Object.is(obj(b.context)[name], cell.row[name])
        )
      )
    : undefined

  const ids = Array.isArray(binding?.assertion_ids)
    ? binding.assertion_ids.map(String)
    : []

  const linked = evidence.filter(
    e => ids.includes(String(e.assertion_id))
  )

  const outcomes = [
    'SUPPORTED',
    'UNSUPPORTED',
    'UNKNOWN',
    'CONFLICT'
  ]

  const metrics: [string, unknown][] = [
    [t("Backend status", "后端状态"), response.status],
    [t("Structural validation", "结构验证"), response.structural_validation],
    [t("Assertion coverage", "断言覆盖率"),
      typeof response.assertion_coverage === 'number'
        ? `${response.assertion_coverage * 100}%`
        : undefined
    ],
    [t("Registry integrity", "注册完整性"), response.integrity]
  ]

  async function validate() {
    setBusy(true)
    setError('')
    setValidation(null)

    try {
      setValidation(await modelApi.validate(model))
    } catch (err) {
      setError(err instanceof Error
        ? err.message
        : String(err))
    } finally {
      setBusy(false)
    }
  }

  return (
    <section className="vmb-panel backend-inspector">
      <div className="studio-kicker">
        {t("05 / BACKEND KNOWLEDGE INSPECTOR", "05 / 后端知识检查器")}
      </div>

      <h3>{t(
        'Authoritative model inspection',
        '后端知识模型检查'
      )}</h3>

      <p className="studio-muted">
        {t(
          'Compiled model data returned by the backend, not a local draft projection.',
          '以下为后端编译模型数据，而非本地草稿预览。'
        )}
      </p>

      <div className="vmb-inspector-metrics">
        {metrics.map(([label, value]) => (
          <div key={label}>
            <small>{label}</small>
            <strong>{knowledgeStatus(value, zh)}</strong>
          </div>
        ))}
      </div>

      {response.frontend_preview_agreement != null && (
        <div className="vmb-agreement">
          <div className="studio-kicker">
            {t("LOCAL PREVIEW / BACKEND COMPARISON", "本地预览 / 后端对比")}
          </div>
          <h4>{show(
            obj(response.frontend_preview_agreement).status
          )}</h4>

          <div className="vmb-inspector-metrics">
            {[
              [t("Provisional rows", "预览决策行"), 'previewRows'],
              [t("Compiled rows", "编译决策行"), 'compiledRows'],
              [t("Matching outcomes", "一致的决策结果"), 'matchedRows'],
              [t("Matching evidence bindings", "一致的证据绑定"), 'matchedBindings']
            ].map(([label, key]) => (
              <div key={key}>
                <small>{label}</small>
                <strong>{show(
                  obj(response.frontend_preview_agreement)[key]
                )}</strong>
              </div>
            ))}
          </div>

          <details>
            <summary>{t("Comparison differences", "比较差异")}</summary>
            <pre>{JSON.stringify(
              obj(response.frontend_preview_agreement).differences,
              null, 2
            )}</pre>
          </details>

          <p className="studio-muted">
            Structural agreement between the local draft projection
            and compiled backend data.
            {t("Not independent factual verification.", "不代表独立事实验证。")}
          </p>
        </div>
      )}

      <div className="vmb-inspector-tabs">
        {[
          ['matrix', t('Decision matrix', '决策矩阵')],
          ['evidence', t('Evidence bindings', '证据绑定')],
          ['fingerprints', t('Fingerprints', '数字指纹')],
          ['validation', t('Validation', '验证')]
        ].map(([key, label]) => (
          <button
            key={key}
            type="button"
            className={tab === key
              ? 'studio-primary'
              : 'studio-secondary'}
            onClick={() => setTab(key)}
          >
            {label}
          </button>
        ))}
      </div>

      {tab === 'matrix' && (
        <>
          <div className="vmb-outcome-grid">
            {outcomes.map(outcome => (
              <div
                key={outcome}
                className={
                  'vmb-summary ' + outcome.toLowerCase()
                }
              >
                <small>{outcome}</small>
                <strong>
                  {decisions.filter(
                    d => d.row.outcome === outcome
                  ).length}
                </strong>
              </div>
            ))}
          </div>

          <p className="studio-muted">
            {decisions.length} compiled decision rows.
            {t("Counts derived from backend model data.", "数量来自后端知识模型数据。")}
          </p>

          <div className="vmb-table-scroll">
            <table className="vmb-table">
              <thead>
                <tr>
                  <th>{t("Version", "版本")}</th>
                  {attributes.map(name => (
                    <th key={name}>{name}</th>
                  ))}
                  <th>{t("Outcome", "结果")}</th>
                  <th>{t("Trace", "溯源")}</th>
                </tr>
              </thead>

              <tbody>
                {decisions.map((d, index) => (
                  <tr key={index}>
                    <td>{d.version}</td>

                    {attributes.map(name => (
                      <td key={name}>
                        {show(d.row[name])}
                      </td>
                    ))}

                    <td>
                      <span className={
                        'vmb-outcome ' +
                        String(d.row.outcome).toLowerCase()
                      }>
                        {knowledgeStatus(d.row.outcome, zh)}
                      </span>
                    </td>

                    <td>
                      <button
                        type="button"
                        className="studio-secondary"
                        onClick={() => {
                          setSelected(index)
                          setTab('evidence')
                        }}
                      >
                        {t("Inspect evidence", "检查证据")}
                      </button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </>
      )}

      {tab === 'evidence' && (
        <>
          <label>
            {t("Select compiled decision", "选择已编译决策")}
            <select
              value={selected}
              onChange={e =>
                setSelected(Number(e.target.value))
              }
            >
              {decisions.map((d, index) => (
                <option key={index} value={index}>
                  {d.version} — {
                    attributes.map(name =>
                      name + ': ' + show(d.row[name])
                    ).join(', ')
                  }
                </option>
              ))}
            </select>
          </label>

          {cell && (
            <div className="studio-notice">
              {t('Outcome', '结果')}: {knowledgeStatus(cell.row.outcome, zh)}
              <br/>
              Semantic verification: {
                show(binding?.semantic_verification)
              }
            </div>
          )}

          <div className="vmb-trace">
            <strong>{t("Compiled decision", "已编译决策")}</strong>
            <span>↓</span>
            <strong>
              {ids.length
                ? ids.join(' · ')
                : t('No reported assertion bindings', '未报告断言绑定')}
            </strong>
          </div>

          {linked.map((e, index) => (
            <article
              key={index}
              className="vmb-assertion"
            >
              <div className="vmb-inline">
                <strong>{show(e.assertion_id)}</strong>
                <span className={
                  'vmb-outcome ' +
                  String(e.outcome).toLowerCase()
                }>
                  {knowledgeStatus(e.outcome, zh)}
                </span>
              </div>

              <p>{t('Version', '版本')}: {show(e.version)}</p>
              <p>{t('Conditions', '条件')}: {show(e.conditions)}</p>

              <h4>{t("Original quotation", "原始引文")}</h4>
              <blockquote>
                {show(e.quote)}
              </blockquote>

              <p>
                {t('Source', '来源')}: {show(e.source_id)} —
                {' '}{show(sources[String(e.source_id)])}
              </p>

              <p>
                Quotation fidelity:
                {' '}{knowledgeStatus(e.quotation_fidelity, zh)}
              </p>

              <p>
                Semantic support:
                {' '}{knowledgeStatus(e.semantic_support, zh)}
              </p>

              <details>
                <summary>{t("Evidence fingerprints", "证据指纹")}</summary>
                <small>{t("Quotation SHA-256", "引文 SHA-256")}</small>
                <pre>{show(e.quote_sha256)}</pre>
                <small>{t("Source SHA-256", "来源 SHA-256")}</small>
                <pre>{show(e.source_sha256)}</pre>
              </details>
            </article>
          ))}

          {ids.filter(id =>
            !evidence.some(e => e.assertion_id === id)
          ).map(id => (
            <p className="studio-error" key={id}>
              Missing assertion record: {id}
            </p>
          ))}
        </>
      )}

      {tab === 'fingerprints' && (
        <>
          <h4>{t("Model identity", "模型身份")}</h4>

          <pre>{show(
            response.model_sha256 ?? response.model_id
          )}</pre>

          <h4>{t("Source manifest", "来源清单")}</h4>

          {Object.entries(manifest).map(([id, hash]) => (
            <article key={id} className="vmb-assertion">
              <strong>{id}</strong>
              <p>{show(sources[id])}</p>
              <small>{t("Source SHA-256", "来源 SHA-256")}</small>
              <pre>{show(hash)}</pre>
            </article>
          ))}

          <h4>{t("Quotation fingerprints", "引文指纹")}</h4>

          {evidence.map((e, index) => (
            <article key={index} className="vmb-assertion">
              <strong>{show(e.assertion_id)}</strong>
              <p>{show(e.quote)}</p>
              <pre>{show(e.quote_sha256)}</pre>
            </article>
          ))}

          <p className="studio-muted">
            {t("Fingerprints are backend-reported values.", "指纹由后端报告。")}
            {t("They do not establish source authenticity.", "这些指纹不能证明来源真实性。")}
          </p>
        </>
      )}

      {tab === 'validation' && (
        <>
          <button
            type="button"
            className="studio-primary"
            disabled={busy}
            onClick={validate}
          >
            {busy ? t('Validating…', '正在验证…') : t('Run backend validation', '执行后端验证')}
          </button>

          {error && (
            <div className="studio-error" role="alert">
              {error}
            </div>
          )}

          {validation !== null && (
            <div className="vmb-assertion">
              <h4>{t("Actual validation response", "实际验证响应")}</h4>
              <pre>{JSON.stringify(
                validation, null, 2
              )}</pre>
            </div>
          )}
        </>
      )}

      <div className="vmb-verification-boundary">
        <h4>{t("Verification boundary", "验证边界")}</h4>

        {([
          [t("Semantic verification", "语义验证"),
            response.semantic_verification ??
            response.factual_verification],
          [t("Independent review", "独立审查"),
            response.independent_review ??
            model.review_status],
          [t("Acceptance authorized", "结论接受授权"),
            response.acceptance_authorized],
          [t("Automatic execution", "自动执行"),
            response.automatic_execution]
        ] as [string, unknown][]).map(([label, value]) => (
          <div className="library-status" key={label}>
            <span>{label}</span>
            <strong>{knowledgeStatus(value, zh)}</strong>
          </div>
        ))}
      </div>
    </section>
  )
}
