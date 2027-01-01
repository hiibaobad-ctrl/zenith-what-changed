import PublicResult from './immersive/PublicResult'
import { knowledgeStatus } from '../utils/knowledgeI18n'
import { useState } from 'react'
import {
  ArrowRight,
  Sparkles,
  ShieldCheck,
  AlertCircle,
  Loader2,
  RotateCcw
} from 'lucide-react'
import { api } from '../services/api'
import './KnowledgeInput.css'

type JsonObject = Record<string, unknown>

type IngestResponse = {
  status?: string
  request?: JsonObject | null
  normalized_text?: string
  extraction_trace?: unknown
  ambiguities?: unknown
  warnings?: unknown
  withheld_facts?: unknown
  requires_confirmation?: boolean
  automatic_execution?: boolean
}

function isObject(value: unknown): value is JsonObject {
  return typeof value === 'object'
    && value !== null
    && !Array.isArray(value)
}

function displayValue(value: unknown): string {
  if (value === null || value === undefined) return ''
  if (typeof value === 'object') return JSON.stringify(value)
  return String(value)
}

export default function KnowledgeInput(
  { zh = false, simple = false }: { zh?: boolean; simple?: boolean }
) {
  const t = (en: string, cn: string) => zh ? cn : en

  const [question, setQuestion] = useState('')
  const [extraction, setExtraction] =
    useState<IngestResponse | null>(null)

  const [draft, setDraft] =
    useState<JsonObject | null>(null)

  const [analysis, setAnalysis] =
    useState<unknown>(null)

  const [confirmed, setConfirmed] = useState(false)
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')

  const blocked =
    extraction?.status === 'UNSUPPORTED_CLAIM' ||
    extraction?.status === 'CLAIM_CONFIRMATION_REQUIRED'

  const facts = isObject(draft?.facts)
    ? draft.facts
    : {}

  const examples = [
    {
      label: t('Software evolution', '软件知识演化'),
      text: 'Does asyncio subprocess work on Windows with the default event loop in Python 3.11?'
    },
    {
      label: t('Chinese question', '中文问题'),
      text: 'Python 3.11 在 Windows 上使用默认事件循环时支持 asyncio 子进程吗？'
    }
  ]

  function resetResults() {
    setExtraction(null)
    setDraft(null)
    setAnalysis(null)
    setConfirmed(false)
    setError('')
  }

  async function extract() {
    if (!question.trim() || busy) return

    resetResults()
    setBusy(true)

    try {
      const response = await api.ingest(question.trim())

      if (!isObject(response) ||
          typeof response.status !== 'string') {
        throw new Error('Invalid ingestion response')
      }

      const result = response as IngestResponse

      setExtraction(result)
      setDraft(
        isObject(result.request)
          ? result.request
          : null
      )
    } catch (e) {
      setError(
        e instanceof Error ? e.message : String(e)
      )
    } finally {
      setBusy(false)
    }
  }

  function updateField(
    key: string,
    value: unknown,
    nested = false
  ) {
    setConfirmed(false)
    setAnalysis(null)

    setDraft(previous => {
      if (!previous) return null

      if (nested) {
        const previousFacts = isObject(previous.facts)
          ? previous.facts
          : {}

        return {
          ...previous,
          facts: {
            ...previousFacts,
            [key]: value
          }
        }
      }

      return { ...previous, [key]: value }
    })
  }

  function field(
    key: string,
    value: unknown,
    nested = false
  ) {
    const publicLabels: Record<string, [string, string]> = {
      claim: ['Knowledge claim', '知识主张'],
      claim_id: ['Knowledge topic', '知识主题'],
      version: ['Version', '版本'],
      application_date: ['Relevant date', '相关日期'],
      date: ['Date', '日期'],
      platform: ['Platform', '使用平台'],
      operating_system: ['Operating system', '操作系统'],
      event_loop: ['Event loop', '事件循环'],
      python_version: ['Python version', 'Python 版本'],
      loan_type: ['Loan category', '贷款类型']
    }

    const translated = publicLabels[key]

    const label = simple && translated
      ? t(translated[0], translated[1])
      : key.replace(/_/g, ' ')

    if (typeof value === 'boolean') {
      return (
        <label key={key} className="ki-field">
          <span>{label}</span>
          <select
            disabled={busy}
            value={String(value)}
            onChange={e =>
              updateField(
                key,
                e.target.value === 'true',
                nested
              )
            }
          >
            <option value="true">{t("True", "是")}</option>
            <option value="false">{t("False", "否")}</option>
          </select>
        </label>
      )
    }

    if (value !== null &&
        typeof value === 'object') {
      return (
        <label key={key} className="ki-field">
          <span>{label}</span>
          <pre>{JSON.stringify(value, null, 2)}</pre>
        </label>
      )
    }

    return (
      <label key={key} className="ki-field">
        <span>{label}</span>
        <input
          disabled={busy}
          type={typeof value === 'number'
            ? 'number'
            : 'text'}
          value={displayValue(value)}
          placeholder={t('Not specified', '未指定')}
          onChange={e => {
            const next = e.target.value

            updateField(
              key,
              next === ''
                ? null
                : typeof value === 'number'
                  ? Number(next)
                  : next,
              nested
            )
          }}
        />
      </label>
    )
  }

  async function analyze() {
    if (!draft || !confirmed || blocked || busy) return

    setBusy(true)
    setError('')
    setAnalysis(null)

    try {
      const response = await api.analyze(draft)
      setAnalysis(response)
    } catch (e) {
      setError(
        e instanceof Error ? e.message : String(e)
      )
    } finally {
      setBusy(false)
    }
  }

  return (
    <section className={
      simple ? 'ki-workspace ki-public' : 'ki-workspace'
    }>
      <div className="ki-heading">
        <div className="ki-kicker">
          <Sparkles size={15}/>
          {t("ZENITH / ADAPTIVE INTELLIGENCE", "ZENITH / 自适应智能")}
        </div>

        <h2>{t(
          'Ask knowledge a question.',
          '向知识提出问题。'
        )}</h2>

        <p>{t(
          'Discover how time, context and evidence affect the answer.',
          '探索时间、条件与证据如何影响答案。'
        )}</p>
      </div>

      <div className="ki-composer">
        <textarea
          value={question}
          disabled={busy}
          onChange={e => {
            setQuestion(e.target.value)
            resetResults()
          }}
          placeholder={t(
            'Enter a knowledge question...',
            '请输入知识问题……'
          )}
        />

        <div className="ki-composer-footer">
          <span>EN / 中文</span>

          <button
            className="ki-primary"
            disabled={!question.trim() || busy}
            onClick={extract}
          >
            {busy
              ? <Loader2 className="ki-spin" size={17}/>
              : <Sparkles size={17}/>}

            {simple
              ? t('Explore my question', '探索我的问题')
              : t('Extract knowledge', '提取知识')}
            <ArrowRight size={17}/>
          </button>
        </div>
      </div>

      <div className="ki-examples">
        {examples.map(example => (
          <button
            key={example.label}
            disabled={busy}
            onClick={() => {
              setQuestion(example.text)
              resetResults()
            }}
          >
            {example.label}
          </button>
        ))}
      </div>

      {error && (
        <div className="ki-warning" role="alert">
          <AlertCircle size={19}/>
          <div>
            <strong>{t(
              'Request unsuccessful',
              '请求未成功'
            )}</strong>
            <p>{knowledgeStatus(error, zh)}</p>
            <small>{t(
              'Check that the compatible backend is available.',
              '请检查兼容的后端服务是否可用。'
            )}</small>
          </div>
        </div>
      )}

      {extraction && (
        <div className="ki-review">
          <div className="ki-kicker">
            {simple
              ? t('ONE MORE STEP', '再完成一步')
              : t("02 / ATTRIBUTE CONFIRMATION", "02 / 属性确认")}
          </div>

          <h3>{t(
            simple
              ? 'Are these details correct?'
              : 'Review your knowledge context',
            simple
              ? '这些信息正确吗？'
              : '确认知识条件'
          )}</h3>

          <span className="ki-status">
            {knowledgeStatus(extraction.status, zh)}
          </span>

          {extraction.normalized_text && (
            <div className="ki-normalized">
              <small>{t(
                'Normalized input',
                '规范化输入'
              )}</small>
              <p>{extraction.normalized_text}</p>
            </div>
          )}

          {draft && (
            <div className="ki-fields">
              {Object.entries(draft)
                .filter(([key]) => key !== 'facts')
                .map(([key, value]) =>
                  field(key, value)
                )}

              {Object.entries(facts)
                .map(([key, value]) =>
                  field(key, value, true)
                )}
            </div>
          )}

          {[
            [t("Ambiguities", "歧义"), extraction.ambiguities],
            [t("Warnings", "警告"), extraction.warnings],
            [t("Withheld facts", "暂未采用的事实"), extraction.withheld_facts],
            [t("Extraction trace", "提取过程"),
              simple ? undefined : extraction.extraction_trace]
          ].map(([label, value]) =>
            value !== undefined &&
            value !== null && (
              <details
                className="ki-details"
                key={String(label)}
              >
                <summary>{String(label)}</summary>
                <pre>{JSON.stringify(value, null, 2)}</pre>
              </details>
            )
          )}

          {blocked ? (
            <div className="ki-warning">
              <AlertCircle size={19}/>
              <p>{t(
                'Reasoning is blocked. Revise or clarify the original question before extracting again.',
                '推理已暂停。请修改或澄清原始问题后重新提取。'
              )}</p>
            </div>
          ) : draft && (
            <>
              <label className="ki-confirm">
                <input
                  type="checkbox"
                  disabled={busy}
                  checked={confirmed}
                  onChange={e =>
                    setConfirmed(e.target.checked)
                  }
                />
                <span>{t(
                  simple
                    ? 'These details are correct.'
                    : 'I have reviewed and confirmed these attributes.',
                  simple
                    ? '这些信息正确。'
                    : '我已检查并确认这些属性。'
                )}</span>
              </label>

              <button
                className="ki-primary"
                disabled={!confirmed || busy}
                onClick={analyze}
              >
                <ShieldCheck size={18}/>
                {simple
                ? t('Show my result', '查看结果')
                : t('Confirm & analyze', '确认并分析')}
                <ArrowRight size={17}/>
              </button>
            </>
          )}
        </div>
      )}

      {analysis !== null && (
        <div className="ki-review">
          <div className="ki-kicker">
            {simple
              ? t('YOUR RESULT', '你的结果')
              : t("03 / ATGR ENGINE RESPONSE", "03 / ATGR 引擎响应")}
          </div>

          <h3>{t(
            simple ? 'What did we discover?' : 'Reasoning result',
            simple ? '我们发现了什么？' : '推理结果'
          )}</h3>

          <p>{t(
            'Model output is not necessarily an independently verified conclusion.',
            '模型输出不一定是经过独立验证的结论。'
          )}</p>

          {simple ? (
            <PublicResult result={analysis} zh={zh}/>
          ) : (
            <pre className="ki-response">
              {JSON.stringify(analysis, null, 2)}
            </pre>
          )}

          <button
            className="ki-reset"
            disabled={busy}
            onClick={() => {
              setQuestion('')
              resetResults()
            }}
          >
            <RotateCcw size={15}/>
            {t('Start another question', '开始新问题')}
          </button>
        </div>
      )}
    </section>
  )
}
