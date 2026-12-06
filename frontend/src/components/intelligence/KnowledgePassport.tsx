import { useState } from 'react'

type Obj = Record<string, unknown>

interface Props {
  model: Obj
  analysis: Obj | null
  comparison: Obj | null
  registration: Obj | null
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
  model, analysis, comparison, registration, zh
}: Props) {
  const t = (en: string, cn: string) => zh ? cn : en
  const [expanded, setExpanded] = useState(false)
  const [message, setMessage] = useState('')

  const identity = registration?.model_id
    ?? analysis?.model_sha256
    ?? comparison?.model_sha256
    ?? null

  const evidence = arr(model.assertion_evidence)
  const bindings = arr(model.row_evidence_bindings)

  const verification = obj(
    analysis?.multi_route_verification
  )

  const dna = obj(comparison?.knowledge_dna)

  const identities = [
    registration?.model_id,
    analysis?.model_sha256,
    comparison?.model_sha256
  ].filter(v => typeof v === 'string')

  const identityMismatch =
    new Set(identities).size > 1

  function createPassport() {
    return {
      passport_schema_version: '1.0',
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
        'Original complete source documents may not be included.',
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
            ZENITH / TRACEABLE KNOWLEDGE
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
          <span>{show(model.domain)}</span>
        </div>

        <div className="passport-identity">
          <small>{t('Model identity', '模型身份')}</small>
          <code>{show(identity)}</code>
        </div>

        {identityMismatch && (
          <div className="studio-error">
            Model identity mismatch across recorded responses.
          </div>
        )}

        <div className="passport-metrics">
          {([
            ['Versions',
              Object.keys(obj(model.versions)).length],
            ['Contextual dimensions',
              Object.keys(obj(model.attributes)).length],
            ['Evidence assertions', evidence.length],
            ['Decision bindings', bindings.length]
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
          ['Compiled knowledge model',
            Object.keys(model).length > 0],
          ['Evidence provenance', evidence.length > 0],
          ['Contextual reasoning', analysis !== null],
          ['Temporal knowledge evolution', comparison !== null],
          ['Multi-route verification',
            Object.keys(verification).length > 0],
          ['Registry identity',
            typeof registration?.model_id === 'string']
        ] as [string, boolean][]).map(([name, present]) => (
          <div className="passport-record" key={name}>
            <span>{name}</span>
            <strong>
              {present ? 'INCLUDED' : 'NOT RECORDED'}
            </strong>
          </div>
        ))}

        <h4>{t(
          'Scientific measurements',
          '科学测量'
        )}</h4>

        <div className="passport-record">
          <span>Current model outcome</span>
          <strong>{show(
            analysis?.candidate ?? analysis?.status
          )}</strong>
        </div>

        <div className="passport-record">
          <span>Knowledge DNA status</span>
          <strong>{show(
            comparison?.knowledge_dna_status
          )}</strong>
        </div>

        <div className="passport-record">
          <span>Verification status</span>
          <strong>{show(verification.status)}</strong>
        </div>

        <div className="passport-record">
          <span>Evidence evolution</span>
          <strong>{show(dna.evidence_evolution)}</strong>
        </div>

        <div className="passport-record">
          <span>Independent acceptance authorized</span>
          <strong>{show(
            analysis?.independent_acceptance_authorized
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
            {expanded ? 'Hide data' : 'Inspect data'}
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
