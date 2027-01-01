import { useState } from 'react'
import { Loader2, ShieldCheck } from 'lucide-react'
import { api } from '../services/api'
import './HistoricalVerification.css'

type HistoricalResult = {
  status?: string
  candidate?: string | null
  supported_candidates?: string[]
  rules_evaluated?: number
  independent_review?: string
  missing_facts?: string[]
  reports?: Array<{
    implemented_checks_status?: string
  }>
}

const cases = [
  {
    id: 'commercial-old',
    date: '2023-09-15',
    loan: 'commercial',
    title: '15 September 2023',
    subtitle: 'Commercial mortgage'
  },
  {
    id: 'fund-old',
    date: '2023-09-15',
    loan: 'provident_fund',
    title: '15 September 2023',
    subtitle: 'Provident fund loan'
  },
  {
    id: 'fund-new',
    date: '2023-11-02',
    loan: 'provident_fund',
    title: '2 November 2023',
    subtitle: 'Provident fund loan'
  }
] as const

function statusText(status: string | undefined, zh: boolean) {
  const labels: Record<string, [string, string]> = {
    IMPLEMENTED_CHECKS_PASSED: [
      'Implemented checks passed',
      '已实现检查通过'
    ],
    VERIFICATION_INCOMPLETE: [
      'Verification incomplete',
      '验证尚未完成'
    ],
    ASK: ['More information required', '需要补充信息'],
    ABSTAIN: ['Insufficient evidence', '证据不足'],
    CONFLICT: ['Conflicting conclusions', '结论存在冲突']
  }

  if (!status) return zh ? '尚未运行' : 'Not run'
  return labels[status]
    ? labels[status][zh ? 1 : 0]
    : status.replace(/_/g, ' ')
}

export default function HistoricalVerification(
  { zh = false }: { zh?: boolean }
) {
  const [results, setResults] =
    useState<Record<string, HistoricalResult>>({})
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState('')

  const t = (en: string, cn: string) => zh ? cn : en

  async function runAll() {
    if (loading) return

    setLoading(true)
    setError('')

    try {
      const entries = await Promise.all(
        cases.map(async item => {
          const response = await api.historicalAnalyze({
            facts: {
              application_date: item.date,
              loan_type: item.loan,
              beijing_home_owned: false,
              commercial_loan_history: true,
              provident_fund_loan_history: false,
              provident_fund_contributor: true
            }
          })

          return [item.id, response as HistoricalResult] as const
        })
      )

      setResults(Object.fromEntries(entries))
    } catch (e) {
      setError(
        e instanceof Error ? e.message : String(e)
      )
    } finally {
      setLoading(false)
    }
  }

  return (
    <section className="panel hv-panel">
      <div className="eyebrow">
        LIVE ATGR / HISTORICAL VERIFICATION
      </div>

      <div className="hv-heading">
        <div>
          <h2>
            {t(
              'Test the three historical cases.',
              '验证三个历史案例。'
            )}
          </h2>
          <p>
            {t(
              'Same illustrative household. Different dates and loan categories.',
              '相同的示例家庭，不同的日期与贷款类型。'
            )}
          </p>
        </div>

        <button
          className="primary-action hv-run-button"
          disabled={loading}
          onClick={runAll}
        >
          {loading
            ? <Loader2 size={17} className="hv-spin" />
            : <ShieldCheck size={17} />}
          {loading
            ? t('Evaluating...', '正在验证...')
            : t('Run all three cases', '运行全部三个案例')}
        </button>
      </div>

      {error && (
        <div className="hv-error" role="alert">
          {t('Backend error: ', '后端错误：')}{error}
        </div>
      )}

      <div className="hv-grid">
        {cases.map((item, index) => {
          const result = results[item.id]

          const passed =
            result?.status === 'IMPLEMENTED_CHECKS_PASSED'

          const unresolved =
            result?.reports?.filter(
              r => r.implemented_checks_status === 'UNKNOWN'
            ).length ?? 0

          const candidate =
            result?.candidate ??
            (result?.supported_candidates?.length
              ? result.supported_candidates.join(', ')
              : t('No candidate accepted', '暂无被接受的候选结论'))

          return (
            <article className="hv-card" key={item.id}>
              <div className="hv-card-top">
                <span className="hv-case-number">
                  CASE 0{index + 1}
                </span>

                <span className={
                  'hv-status ' +
                  (passed ? 'is-pass' : result ? 'is-pending' : 'is-idle')
                }>
                  {statusText(result?.status, zh)}
                </span>
              </div>

              <h3>{item.title}</h3>
              <p className="hv-subtitle">{item.subtitle}</p>

              {result ? (
                <>
                  <div className="hv-candidate">
                    <small>
                      {t('CONDITIONAL CANDIDATE', '条件性候选结论')}
                    </small>
                    <strong>{candidate}</strong>
                  </div>

                  <div className="hv-metrics">
                    <div>
                      <span>{t('Rules evaluated', '评估规则')}</span>
                      <strong>
                        {result.rules_evaluated ?? result.reports?.length ?? 0}
                      </strong>
                    </div>
                    <div>
                      <span>{t('Unresolved rules', '未解决规则')}</span>
                      <strong>{unresolved}</strong>
                    </div>
                  </div>

                  <div className="hv-review">
                    <span>{t('Independent review', '独立审查')}</span>
                    <strong>
                      {result.independent_review ?? 'PENDING'}
                    </strong>
                  </div>

                  {result.missing_facts &&
                    result.missing_facts.length > 0 && (
                      <p className="hv-missing">
                        {t('Missing: ', '缺少：')}
                        {result.missing_facts.join(', ')}
                      </p>
                    )}
                </>
              ) : (
                <p className="hv-not-run">
                  {t(
                    'Run the verification to inspect this case.',
                    '运行验证以查看此案例。'
                  )}
                </p>
              )}
            </article>
          )
        })}
      </div>

      <p className="hv-disclaimer">
        {t(
          'Bounded historical research demonstration using saved evidence. Passed implementation checks do not constitute independent verification or legal advice. Independent review remains pending.',
          '基于已保存证据的有限历史研究演示。实现检查通过不代表独立验证或法律意见。独立审查仍待完成。'
        )}
      </p>
    </section>
  )
}