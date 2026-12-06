import ProposalImport from './ProposalImport'
import { knowledgeStatus } from '../../utils/knowledgeI18n'
import { useState } from 'react'
import { studioApi } from '../../services/api'

type JsonObject = Record<string, unknown>

interface Props {
  zh: boolean
  onProposal: (result: JsonObject, input: JsonObject) => void
  onManual: (input: JsonObject) => void
}

export default function KnowledgeGateway({
  zh,
  onProposal,
  onManual
}: Props) {
  const t = (en: string, cn: string) => zh ? cn : en

  const [claim, setClaim] = useState('')
  const [domain, setDomain] = useState('')
  const [reference, setReference] = useState('')
  const [source, setSource] = useState('')
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')
  const [response, setResponse] = useState<unknown>(null)

  const ready = Boolean(
    claim.trim() && domain.trim() &&
    reference.trim() && source.trim()
  )

  function payload(): JsonObject {
    return {
      domain: domain.trim(),
      claim_id: 'CLAIM_' + Date.now(),
      claim: claim.trim(),
      sources: [{
        source_id: 'S1',
        reference: reference.trim(),
        text: source.trim()
      }]
    }
  }

  async function propose() {
    if (!ready || busy) return

    setBusy(true)
    setError('')
    setResponse(null)

    const input = payload()

    try {
      const result = await studioApi.propose(input)
      setResponse(result)

      if (!result || typeof result !== 'object') {
        throw new Error('Invalid backend response')
      }

      const record = result as JsonObject

      if (record.status !== 'AI_PROPOSAL_REVIEW_REQUIRED') {
        throw new Error(
          String(record.reason || record.status || 'Proposal rejected')
        )
      }

      onProposal(record, input)

    } catch (err) {
      setError(
        err instanceof Error ? err.message : String(err)
      )
    } finally {
      setBusy(false)
    }
  }

  function loadExample() {
    setDomain('software_export')
    setClaim(t(
      'Batch export is supported.',
      '支持批量导出。'
    ))
    setReference(t(
      'Synthetic test documentation',
      '合成测试文档'
    ))
    setSource(t(
      'Version 1 supports batch export on desktop. Version 1 does not support batch export on mobile. Version 2 supports batch export on desktop and mobile.',
      '版本1在桌面端支持批量导出。版本1在移动端不支持批量导出。版本2在桌面端和移动端均支持批量导出。'
    ))
    setError('')
    setResponse(null)
  }

  return (
    <section className="studio-gateway">
      <div className="studio-kicker">
        {t("ZENITH / KNOWLEDGE CONSTRUCTION", "ZENITH / 知识构建")}
      </div>

      <h2>{t(
        'Begin an investigation',
        '开始知识调查'
      )}</h2>

      <p className="studio-muted">{t(
        'Supply a claim and its evidence. Construct a reviewable temporal knowledge model.',
        '提供知识主张及证据，构建可审查的时序知识模型。'
      )}</p>

      <ProposalImport zh={zh} onImport={onProposal}/>

      <fieldset disabled={busy}>
        <label>
          {t('Knowledge domain', '知识领域')}
          <input
            value={domain}
            onChange={e => setDomain(e.target.value)}
            placeholder="software_export"
            maxLength={100}
          />
        </label>

        <label>
          {t('Claim to investigate', '待调查的知识主张')}
          <textarea
            value={claim}
            onChange={e => setClaim(e.target.value)}
            rows={2}
            maxLength={2000}
          />
        </label>

        <label>
          {t('Source reference', '证据来源')}
          <input
            value={reference}
            onChange={e => setReference(e.target.value)}
            placeholder={t('Document title or URL', '文档标题或链接')}
            maxLength={2000}
          />
        </label>

        <label>
          {t('Original source passage', '原始证据文本')}
          <textarea
            value={source}
            onChange={e => setSource(e.target.value)}
            rows={6}
            maxLength={12000}
          />
        </label>

        <div className="studio-actions">
          <button
            type="button"
            className="studio-primary"
            disabled={!ready || busy}
            onClick={propose}
          >
            {busy
              ? t('Extracting knowledge…', '正在提取知识…')
              : t('Generate AI proposal', '生成AI知识草案')}
          </button>

          <button
            type="button"
            className="studio-secondary"
            disabled={!ready || busy}
            onClick={() => onManual(payload())}
          >
            {t('Build manually', '手动构建')}
          </button>

          <button
            type="button"
            className="studio-secondary"
            onClick={loadExample}
          >
            {t('Load test example', '加载测试示例')}
          </button>
        </div>
      </fieldset>

      <div className="studio-notice">
        {t(
          'AI proposals require human review. Structural validity does not establish factual truth.',
          'AI草案需要人工审查。结构有效不代表事实已验证。'
        )}
      </div>

      {error && (
        <div className="studio-error" role="alert">
          <strong>{t('Proposal unsuccessful', '知识提取未成功')}</strong>
          <p>{knowledgeStatus(error, zh)}</p>
          <p>{t(
            'Review the source or continue with manual construction.',
            '请检查证据文本，或继续手动构建。'
          )}</p>
        </div>
      )}

      {response !== null && (
        <details>
          <summary>{t('Technical response', '技术响应')}</summary>
          <pre>{JSON.stringify(response, null, 2)}</pre>
        </details>
      )}
    </section>
  )
}
