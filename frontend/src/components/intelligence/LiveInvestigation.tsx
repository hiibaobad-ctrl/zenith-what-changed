import KnowledgePassport from './KnowledgePassport'
import EvidenceLab from './EvidenceLab'
import KnowledgeDNA from './KnowledgeDNA'
import GranularSpace from './GranularSpace'
import { useState } from 'react'
import { modelApi, studioApi } from '../../services/api'

type Obj = Record<string, unknown>

function obj(value: unknown): Obj {
  return value && typeof value === 'object' && !Array.isArray(value)
    ? value as Obj : {}
}

function arr(value: unknown): unknown[] {
  return Array.isArray(value) ? value : []
}

function show(value: unknown): string {
  if (value === null || value === undefined) return '—'
  return typeof value === 'object'
    ? JSON.stringify(value)
    : String(value)
}

export default function LiveInvestigation({
  model, zh
}: {
  model: Obj
  zh: boolean
}) {
  const t = (en: string, cn: string) => zh ? cn : en
  const versions = Object.keys(obj(model.versions))
  const attributes = Object.entries(obj(model.attributes))

  const [version, setVersion] = useState(versions[0] ?? '')
  const [before, setBefore] = useState(versions[0] ?? '')
  const [after, setAfter] = useState(versions[versions.length - 1] ?? '')
  const [facts, setFacts] = useState<Obj>({})
  const [analysis, setAnalysis] = useState<Obj | null>(null)
  const [comparison, setComparison] = useState<Obj | null>(null)
  const [registration, setRegistration] = useState<Obj | null>(null)
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')

  function invalidate() {
    setAnalysis(null)
    setComparison(null)
    setError('')
  }

  async function run(
    mode: 'analyze' | 'compare' | 'register',
    currentFacts: Obj = facts
  ) {
    if (busy) return
    setBusy(true)
    setError('')

    if (mode === 'analyze') setAnalysis(null)
    if (mode === 'compare') setComparison(null)
    if (mode === 'register') setRegistration(null)

    try {
      const response = mode === 'analyze'
        ? await modelApi.analyze(model, version, currentFacts)
        : mode === 'compare'
          ? await modelApi.compare(model, before, after, facts)
          : await studioApi.register(model)

      const result = obj(response)

      if (!Object.keys(result).length) {
        throw new Error('Invalid backend response')
      }

      if (mode === 'analyze') setAnalysis(result)
      if (mode === 'compare') setComparison(result)
      if (mode === 'register') setRegistration(result)

    } catch (err) {
      setError(err instanceof Error ? err.message : String(err))
    } finally {
      setBusy(false)
    }
  }

  function refine(field: string, value: unknown) {
    if (busy) return

    const allowed = arr(obj(model.attributes)[field])

    if (!allowed.some(v => Object.is(v, value))) {
      setError('Invalid refinement value.')
      return
    }

    const next = { ...facts, [field]: value }

    setFacts(next)
    setComparison(null)
    void run('analyze', next)
  }

  const refinement = obj(analysis?.refinement)
  const inspection = obj(refinement.inspection)
  const contexts = arr(analysis?.compatible_contexts)
  const gains = obj(refinement.information_gain)
  const verification = obj(analysis?.multi_route_verification)

  const earlier = obj(comparison?.before)
  const later = obj(comparison?.after)

  function entropy(result: Obj) {
    return show(obj(obj(result.refinement).inspection).entropy)
  }

  return (
    <section className="live-investigation">
      <div className="studio-kicker">
        ATGR / LIVE INVESTIGATION
      </div>

      <h2>{t('Living Decision Space', '动态决策空间')}</h2>

      <p className="studio-muted">
        {t(
          'Change contextual facts and investigate the model.',
          '改变上下文事实并探索知识模型。'
        )}
      </p>

      <fieldset disabled={busy}>
        <div className="live-controls">
          <label>
            {t('Knowledge version', '知识版本')}
            <select value={version} onChange={e => {
              setVersion(e.target.value)
              invalidate()
            }}>
              {versions.map(v => <option key={v}>{v}</option>)}
            </select>
          </label>

          {attributes.map(([name, values]) => (
            <label key={name}>
              {name}
              <select
                value={
                  Object.prototype.hasOwnProperty.call(facts, name)
                    ? String(arr(values).findIndex(v => Object.is(v, facts[name])))
                    : ''
                }
                onChange={e => {
                  const next = {...facts}
                  if (e.target.value === '') delete next[name]
                  else next[name] = arr(values)[Number(e.target.value)]
                  setFacts(next)
                  invalidate()
                }}
              >
                <option value="">
                  {t('Unknown / unspecified', '未知 / 未指定')}
                </option>
                {arr(values).map((value, i) => (
                  <option key={i} value={i}>{show(value)}</option>
                ))}
              </select>
            </label>
          ))}
        </div>

        <button
          type="button"
          className="studio-primary"
          disabled={!version || busy}
          onClick={() => run('analyze')}
        >
          {t('Analyze context', '分析上下文')}
        </button>
      </fieldset>

      {analysis && (
        <>
          <div className="live-result">
            <small>{show(analysis.status)}</small>
            <h3>{analysis.status === 'ASK'
              ? t('Clarification required', '需要补充信息')
              : analysis.candidate != null
                ? show(analysis.candidate)
                : t('No candidate established', '尚无候选结论')
            }</h3>
            <p>{t(
              'Model output is not independent factual verification.',
              '模型输出不代表独立事实验证。'
            )}</p>
          </div>

          <div className="live-metrics">
            <div>
              <small>{t('Decision entropy', '决策熵')}</small>
              <strong>{show(inspection.entropy)}</strong>
              <small>bits</small>
            </div>
            <div>
              <small>{t('Compatible contexts', '兼容上下文')}</small>
              <strong>{Array.isArray(analysis.compatible_contexts)
                ? contexts.length : '—'}</strong>
            </div>
            <div>
              <small>{t('Verification', '验证')}</small>
              <strong>{show(verification.status ??
                obj(analysis.verification_gate).status)}</strong>
            </div>
          </div>

          <GranularSpace
            analysis={analysis}
            zh={zh}
            busy={busy}
            onRefine={refine}
          />

          <EvidenceLab
            analysis={analysis}
            zh={zh}
          />

          <h3>{t('Compatible contexts', '兼容上下文')}</h3>

          <div className="live-granules">
            {contexts.map((context, i) => (
              <article key={i} data-outcome={show(obj(context).outcome)}>
                <strong>{show(obj(context).outcome)}</strong>
                {Object.entries(obj(context))
                  .filter(([key]) => key !== 'outcome')
                  .map(([key, value]) => (
                    <small key={key}>{key}: {show(value)}</small>
                  ))}
              </article>
            ))}
          </div>

          {Object.keys(gains).length > 0 && (
            <section>
              <h3>{t('Information gain', '信息增益')}</h3>
              {Object.entries(gains).map(([key, value]) => (
                <div className="live-gain" key={key}>
                  <span>{key}</span>
                  <meter min={0}
                    max={Math.max(1, Number(inspection.entropy) || 1)}
                    value={typeof value === 'number' ? value : 0}/>
                  <strong>{show(value)} bits</strong>
                </div>
              ))}
            </section>
          )}

          {analysis.status === 'ASK' && (
            <div className="studio-notice">
              {t('Recommended clarification', '建议补充属性')}:
              {' '}{show(refinement.refinement_field ??
                analysis.missing_fields)}
            </div>
          )}

          <details>
            <summary>{t('Technical analysis', '技术分析')}</summary>
            <pre>{JSON.stringify(analysis, null, 2)}</pre>
          </details>
        </>
      )}

      <div className="studio-kicker live-section-title">
        KNOWLEDGE TIME MACHINE
      </div>

      <h2>{t('Compare knowledge states', '比较知识状态')}</h2>

      <p className="studio-muted">
        {t('The same selected facts are used in both versions.',
          '两个版本使用相同的已选上下文。')}
      </p>

      <fieldset disabled={busy}>
        <div className="live-controls">
          <label>
            {t('Earlier version', '早期版本')}
            <select value={before} onChange={e => {
              setBefore(e.target.value)
              setComparison(null)
            }}>
              {versions.map(v => <option key={v}>{v}</option>)}
            </select>
          </label>
          <label>
            {t('Later version', '后期版本')}
            <select value={after} onChange={e => {
              setAfter(e.target.value)
              setComparison(null)
            }}>
              {versions.map(v => <option key={v}>{v}</option>)}
            </select>
          </label>
        </div>

        <button
          type="button"
          className="studio-primary"
          disabled={busy || !before || !after || before === after}
          onClick={() => run('compare')}
        >
          {t('Compare versions', '比较版本')}
        </button>
      </fieldset>

      {comparison && (
        <>
          <div className="live-metrics">
            <div>
              <small>{before}</small>
              <strong>{show(earlier.candidate ?? earlier.status)}</strong>
              <small>{entropy(earlier)} bits</small>
            </div>
            <div>
              <small>{after}</small>
              <strong>{show(later.candidate ?? later.status)}</strong>
              <small>{entropy(later)} bits</small>
            </div>
          </div>

          <KnowledgeDNA
            comparison={comparison}
            zh={zh}
          />

          <div className="live-controls">
            <article className="live-change">
              <small>{t('Removed questions', '消失的上下文问题')}</small>
              <strong>{show(comparison.model_removed_questions)}</strong>
            </article>
            <article className="live-change">
              <small>{t('Emerging questions', '新增的上下文问题')}</small>
              <strong>{show(comparison.model_emerged_questions)}</strong>
            </article>
          </div>

          <div className="studio-notice">
            {t('Outcome changed', '结果变化')}:
            {' '}{comparison.outcome_changed === true
              ? t('Yes', '是')
              : comparison.outcome_changed === false
                ? t('No', '否')
                : t('Not established', '尚未确定')}
            <br/>
            {t('Operational question elimination', '实际问题消除授权')}:
            {' '}{show(comparison.operational_question_elimination)}
          </div>

          <details>
            <summary>{t('Full Knowledge DNA response', '完整知识DNA响应')}</summary>
            <pre>{JSON.stringify(comparison, null, 2)}</pre>
          </details>
        </>
      )}

      <div className="studio-actions">
        <button type="button" className="studio-secondary"
          disabled={busy}
          onClick={() => run('register')}>
          {t('Save to knowledge library', '保存到知识库')}
        </button>
      </div>

      {registration && (
        <div className="studio-notice">
          {show(registration.status)}
          {' · '}{show(registration.model_id)}
        </div>
      )}

      {busy && <p role="status">{t('Processing…', '正在处理…')}</p>}
      {error && <div className="studio-error" role="alert">{error}</div>}

      <KnowledgePassport
        model={model}
        analysis={analysis}
        comparison={comparison}
        registration={registration}
        zh={zh}
      />

    </section>
  )
}
