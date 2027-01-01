import { useState } from 'react'

type Obj = Record<string, unknown>

interface Props {
  zh: boolean
  onImport: (response: Obj, input: Obj) => void
}

function isObject(value: unknown): value is Obj {
  return Boolean(
    value &&
    typeof value === 'object' &&
    !Array.isArray(value)
  )
}

export default function ProposalImport({
  zh, onImport
}: Props) {
  const t = (en: string, cn: string) => zh ? cn : en

  const [requestFile, setRequestFile] =
    useState<File | null>(null)

  const [responseFile, setResponseFile] =
    useState<File | null>(null)

  const [error, setError] = useState('')
  const [busy, setBusy] = useState(false)

  async function importProposal() {
    if (!requestFile || !responseFile || busy) return

    setBusy(true)
    setError('')

    try {
      const request = JSON.parse(await requestFile.text())
      const response = JSON.parse(await responseFile.text())

      if (!isObject(request) || !isObject(response)) {
        throw new Error('Invalid experiment JSON.')
      }

      if (
        typeof request.domain !== 'string' ||
        typeof request.claim_id !== 'string' ||
        typeof request.claim !== 'string' ||
        !Array.isArray(request.sources)
      ) {
        throw new Error('Invalid original request.')
      }

      if (response.status !== 'AI_PROPOSAL_REVIEW_REQUIRED') {
        throw new Error('Response is not a reviewable AI proposal.')
      }

      const model = response.model

      if (!isObject(model)) {
        throw new Error('Compiled proposal model is missing.')
      }

      if (
        model.claim_id !== request.claim_id ||
        model.claim !== request.claim ||
        model.domain !== request.domain
      ) {
        throw new Error('Request and response identities do not match.')
      }

      const normalized = response.normalized_proposal

      if (
        !isObject(normalized) ||
        !isObject(normalized.attributes) ||
        !Array.isArray(normalized.versions) ||
        !Array.isArray(normalized.assertions)
      ) {
        throw new Error('Normalized proposal is missing or invalid.')
      }

      if (
        response.acceptance_authorized !== false ||
        response.automatic_execution !== false ||
        response.human_confirmation_required !== true
      ) {
        throw new Error('Unexpected proposal authorization state.')
      }

      for (const assertion of normalized.assertions) {
        if (!isObject(assertion)) {
          throw new Error('Invalid normalized assertion.')
        }

        const source = request.sources.find(
          (item: unknown) =>
            isObject(item) &&
            item.source_id === assertion.source_id
        )

        if (
          !source ||
          typeof source.text !== 'string' ||
          typeof assertion.quote !== 'string' ||
          !assertion.quote.trim() ||
          !source.text.includes(assertion.quote)
        ) {
          throw new Error('Assertion quotation does not match its source.')
        }
      }

      onImport(response, request)

    } catch (err) {
      setError(
        err instanceof Error ? err.message : String(err)
      )
    } finally {
      setBusy(false)
    }
  }

  return (
    <details className="proposal-import">
      <summary>
        {t(
          'Import a saved AI investigation',
          '导入已保存的AI调查'
        )}
      </summary>

      <div className="proposal-import-body">
        <div className="studio-kicker">
          {t(
            'REPRODUCIBLE INVESTIGATION',
            '可复现知识调查'
          )}
        </div>

        <h3>{t(
          'Replay an original AI proposal',
          '重放原始AI知识草案'
        )}</h3>

        <p className="studio-muted">{t(
          'Import an original request and response without repeating AI inference.',
          '导入原始请求及响应，无需重复AI推理。'
        )}</p>

        <label>
          {t('Original request JSON', '原始请求 JSON')}

          <input
            type="file"
            accept=".json,application/json"
            onChange={e =>
              setRequestFile(e.target.files?.[0] ?? null)
            }
          />
        </label>

        <label>
          {t('Original AI response JSON', '原始AI响应 JSON')}

          <input
            type="file"
            accept=".json,application/json"
            onChange={e =>
              setResponseFile(e.target.files?.[0] ?? null)
            }
          />
        </label>

        <button
          type="button"
          className="studio-primary"
          disabled={!requestFile || !responseFile || busy}
          onClick={importProposal}
        >
          {busy
            ? t('Checking files…', '正在检查文件……')
            : t('Import for human review', '导入并进行人工审查')}
        </button>

        {error && (
          <p className="studio-error" role="alert">
            {error}
          </p>
        )}

        <div className="studio-notice">
          {t(
            'Imported proposals remain unverified. Import does not authorize acceptance or execution.',
            '导入的草案仍未经验证。导入不会授权接受或执行。'
          )}
        </div>
      </div>
    </details>
  )
}
