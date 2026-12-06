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
    ['Backend status', response.status],
    ['Structural validation', response.structural_validation],
    ['Assertion coverage',
      typeof response.assertion_coverage === 'number'
        ? `${response.assertion_coverage * 100}%`
        : undefined
    ],
    ['Registry integrity', response.integrity]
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
        05 / BACKEND KNOWLEDGE INSPECTOR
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
            <strong>{show(value)}</strong>
          </div>
        ))}
      </div>

      {response.frontend_preview_agreement != null && (
        <div className="vmb-agreement">
          <div className="studio-kicker">
            LOCAL PREVIEW / BACKEND COMPARISON
          </div>
          <h4>{show(
            obj(response.frontend_preview_agreement).status
          )}</h4>

          <div className="vmb-inspector-metrics">
            {[
              ['Provisional rows', 'previewRows'],
              ['Compiled rows', 'compiledRows'],
              ['Matching outcomes', 'matchedRows'],
              ['Matching evidence bindings', 'matchedBindings']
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
            <summary>Comparison differences</summary>
            <pre>{JSON.stringify(
              obj(response.frontend_preview_agreement).differences,
              null, 2
            )}</pre>
          </details>

          <p className="studio-muted">
            Structural agreement between the local draft projection
            and compiled backend data.
            Not independent factual verification.
          </p>
        </div>
      )}

      <div className="vmb-inspector-tabs">
        {[
          ['matrix', 'Decision matrix'],
          ['evidence', 'Evidence bindings'],
          ['fingerprints', 'Fingerprints'],
          ['validation', 'Validation']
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
            Counts derived from backend model data.
          </p>

          <div className="vmb-table-scroll">
            <table className="vmb-table">
              <thead>
                <tr>
                  <th>Version</th>
                  {attributes.map(name => (
                    <th key={name}>{name}</th>
                  ))}
                  <th>Outcome</th>
                  <th>Trace</th>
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
                        {show(d.row.outcome)}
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
                        Inspect evidence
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
            Select compiled decision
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
              Outcome: {show(cell.row.outcome)}
              <br/>
              Semantic verification: {
                show(binding?.semantic_verification)
              }
            </div>
          )}

          <div className="vmb-trace">
            <strong>Compiled decision</strong>
            <span>↓</span>
            <strong>
              {ids.length
                ? ids.join(' · ')
                : 'No reported assertion bindings'}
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
                  {show(e.outcome)}
                </span>
              </div>

              <p>Version: {show(e.version)}</p>
              <p>Conditions: {show(e.conditions)}</p>

              <h4>Original quotation</h4>
              <blockquote>
                {show(e.quote)}
              </blockquote>

              <p>
                Source: {show(e.source_id)} —
                {' '}{show(sources[String(e.source_id)])}
              </p>

              <p>
                Quotation fidelity:
                {' '}{show(e.quotation_fidelity)}
              </p>

              <p>
                Semantic support:
                {' '}{show(e.semantic_support)}
              </p>

              <details>
                <summary>Evidence fingerprints</summary>
                <small>Quotation SHA-256</small>
                <pre>{show(e.quote_sha256)}</pre>
                <small>Source SHA-256</small>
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
          <h4>Model identity</h4>

          <pre>{show(
            response.model_sha256 ?? response.model_id
          )}</pre>

          <h4>Source manifest</h4>

          {Object.entries(manifest).map(([id, hash]) => (
            <article key={id} className="vmb-assertion">
              <strong>{id}</strong>
              <p>{show(sources[id])}</p>
              <small>Source SHA-256</small>
              <pre>{show(hash)}</pre>
            </article>
          ))}

          <h4>Quotation fingerprints</h4>

          {evidence.map((e, index) => (
            <article key={index} className="vmb-assertion">
              <strong>{show(e.assertion_id)}</strong>
              <p>{show(e.quote)}</p>
              <pre>{show(e.quote_sha256)}</pre>
            </article>
          ))}

          <p className="studio-muted">
            Fingerprints are backend-reported values.
            They do not establish source authenticity.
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
            {busy ? 'Validating…' : 'Run backend validation'}
          </button>

          {error && (
            <div className="studio-error" role="alert">
              {error}
            </div>
          )}

          {validation !== null && (
            <div className="vmb-assertion">
              <h4>Actual validation response</h4>
              <pre>{JSON.stringify(
                validation, null, 2
              )}</pre>
            </div>
          )}
        </>
      )}

      <div className="vmb-verification-boundary">
        <h4>Verification boundary</h4>

        {([
          ['Semantic verification',
            response.semantic_verification ??
            response.factual_verification],
          ['Independent review',
            response.independent_review ??
            model.review_status],
          ['Acceptance authorized',
            response.acceptance_authorized],
          ['Automatic execution',
            response.automatic_execution]
        ] as [string, unknown][]).map(([label, value]) => (
          <div className="library-status" key={label}>
            <span>{label}</span>
            <strong>{show(value)}</strong>
          </div>
        ))}
      </div>
    </section>
  )
}
