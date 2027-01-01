import AdvancedDisclosure from '../immersive/AdvancedDisclosure'
import ScientificObservatory from './ScientificObservatory'
import {
  isExecutionBlocked,
  executionGateStatus
} from '../../utils/evidenceExecution'
import RestoredEvidence from './RestoredEvidence'
import LivingKnowledgeGraph from './LivingKnowledgeGraph'
import PersistentIntegrity from './PersistentIntegrity'
import { prepareSourceSnapshots } from '../../utils/sourceSnapshots'
import { knowledgeStatus } from '../../utils/knowledgeI18n'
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
  model, provenance, retrieval, zh
}: {
  model: Obj
  provenance: Obj
  retrieval: Obj | null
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
  const [activePanel, setActivePanel] = useState<
    'decision' | 'dna' | 'evidence' | 'passport'
  >('decision')

  const [latestExecution, setLatestExecution] =
    useState<Obj | null>(null)

  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')

  const persistentRecord = retrieval ?? registration

  const persistentId =
    typeof persistentRecord?.model_id === 'string'
      ? persistentRecord.model_id
      : null

  const analysisBlocked = isExecutionBlocked(analysis)
  const comparisonBlocked = isExecutionBlocked(comparison)

  const executableAnalysis = analysisBlocked ? null : analysis
  const executableComparison = comparisonBlocked ? null : comparison

  function invalidate() {
    setLatestExecution(null)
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
      if (
        mode !== 'register' &&
        persistentRecord &&
        !persistentId
      ) {
        throw new Error(
          'Persistent model identity unavailable; reasoning refused.'
        )
      }

      const response = mode === 'analyze'
        ? persistentId
          ? await studioApi.analyzeRegistered(
              persistentId, version, currentFacts
            )
          : await modelApi.analyze(model, version, currentFacts)
        : mode === 'compare'
          ? persistentId
            ? await studioApi.compareRegistered(
                persistentId, before, after, facts
              )
            : await modelApi.compare(model, before, after, facts)
          : await studioApi.register(
              model,
              await prepareSourceSnapshots(model, provenance)
            )

      const result = obj(response)

      if (!Object.keys(result).length) {
        throw new Error('Invalid backend response')
      }

      if (
        mode !== 'register' &&
        isExecutionBlocked(result)
      ) {
        if (
          !persistentId ||
          (
            result.model_id != null &&
            result.model_id !== persistentId
          )
        ) {
          throw new Error(
            'Blocked execution identity mismatch'
          )
        }

        const sameBlockedCondition = (previous: Obj | null) =>
          isExecutionBlocked(previous) &&
          executionGateStatus(previous) === executionGateStatus(result) &&
          JSON.stringify(previous?.evidence_execution_gate) ===
            JSON.stringify(result.evidence_execution_gate)

        setAnalysis(previous =>
          mode === 'analyze' ? result :
          sameBlockedCondition(previous) ? previous : null
        )

        setComparison(previous =>
          mode === 'compare' ? result :
          sameBlockedCondition(previous) ? previous : null
        )

        setLatestExecution(result)
        return
      }

      if (
        persistentId &&
        mode !== 'register' &&
        (
          result.registered_model_used !== true ||
          result.model_id !== persistentId
        )
      ) {
        throw new Error(
          'Registered-model reasoning identity mismatch'
        )
      }

      if (
        mode === 'register' &&
        (
          result.status !== 'MODEL_REGISTERED' ||
          result.model_integrity !== 'PASS' ||
          result.integrity !== 'PASS'
        )
      ) {
        throw new Error(
          'Persistent registration integrity not established'
        )
      }

      if (mode !== 'register') {
        setLatestExecution(result)
      }

      if (mode === 'analyze') {
        setAnalysis(result)
        setComparison(previous =>
          isExecutionBlocked(previous) ? null : previous
        )
      }

      if (mode === 'compare') {
        setComparison(result)
        setAnalysis(previous =>
          isExecutionBlocked(previous) ? null : previous
        )
      }
      if (mode === 'register') {
        setLatestExecution(null)
        setRegistration(result)
        setAnalysis(null)
        setComparison(null)
      }

    } catch (err) {
      setLatestExecution(null)
      setAnalysis(null)
      setComparison(null)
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
    <section className="live-investigation v9-investigation">

      <header className="v9-investigation-header">
        <div className="studio-kicker">
          {t('LIVE KNOWLEDGE ENGINE', '实时知识引擎')}
        </div>
        <h2>{String(model.claim ?? '')}</h2>
        <p className="studio-muted">
          {t(
            'One knowledge model. Multiple scientific perspectives.',
            '一个知识模型，多种科学分析视角。'
          )}
        </p>
      </header>

      <div className="v9-workspace">

        <nav className="v9-sidebar"
          aria-label={t('Scientific modules', '科学分析模块')}>

          <small>{t('INVESTIGATION', '知识调查')}</small>

          {([
            ['decision', '01', 'Does it apply?', '是否适用？'],
            ['dna', '02', 'What changed?', '发生了什么变化？'],
            ['evidence', '03', 'Check the evidence', '检查证据'],
            ['passport', '04', 'Save investigation', '保存调查']
          ] as const).map(([id, number, en, cn]) => (
            <button
              type="button"
              key={id}
              aria-current={activePanel === id ? 'page' : undefined}
              className={activePanel === id ? 'active' : ''}
              onClick={() => setActivePanel(id)}
            >
              <span className="v9-nav-number">{number}</span>
              <span>{t(en, cn)}</span>
            </button>
          ))}

          <div className="v9-sidebar-summary">
            <small>{t('KNOWLEDGE STATE', '知识状态')}</small>
            <strong>{knowledgeStatus(version, zh)}</strong>

            <span>
              {t('Selected facts', '已选条件')}:
              {' '}{Object.keys(facts).length}
            </span>

            <span>
              {t('Analysis', '分析')}:
              {' '}{analysisBlocked
                ? t('Blocked', '已阻止')
                : analysis
                ? t('Recorded', '已记录')
                : t('Not run', '未执行')}
            </span>

            <span>
              {t('Comparison', '时序比较')}:
              {' '}{comparisonBlocked
                ? t('Blocked', '已阻止')
                : comparison
                ? t('Recorded', '已记录')
                : t('Not run', '未执行')}
            </span>
          </div>

        </nav>

        <main className="v9-workspace-content">

        {persistentId && (
          <div className="studio-notice">
            {t(
              'Persistent reasoning mode — executing by registered model ID.',
              '持久化推理模式 — 使用已注册模型标识执行推理。'
            )}
            <details>
              <summary>{t('Model ID', '模型标识')}</summary>
              <pre>{persistentId}</pre>
            </details>
          </div>
        )}

        {retrieval && !persistentId && (
          <div className="studio-error">
            {t(
              'Persistent integrity is not established.',
              '持久化完整性尚未建立。'
            )}
          </div>
        )}

        {busy && (
          <p role="status">{t('Processing…', '正在处理…')}</p>
        )}

        {error && (
          <div className="studio-error" role="alert">{knowledgeStatus(error, zh)}</div>
        )}

        {latestExecution?.evidence_execution_gate != null && (
          <div className="studio-notice">
            <strong>{t(
              'Latest execution-time evidence check',
              '最近一次执行时的证据检查'
            )}</strong>
            {' · '}
            {executionGateStatus(latestExecution)}
            <p>{t(
              'This records the latest reasoning request, not continuous monitoring of evidence storage.',
              '此状态记录最近一次推理请求，并非对证据存储的持续监测。'
            )}</p>
          </div>
        )}

        {(analysisBlocked || comparisonBlocked) && (
          <section className="execution-blocked" role="alert">
            <small>{t(
              'EVIDENCE INTEGRITY GATE',
              '证据完整性门控'
            )}</small>

            <h3>{t(
              'Reasoning blocked',
              '推理已阻止'
            )}</h3>

            <p>{t(
              'The backend refused execution. No new decision or temporal measurement has been established.',
              '后端已拒绝执行，未建立新的决策或时序测量结果。'
            )}</p>

            <strong>
              {executionGateStatus(
                analysisBlocked ? analysis : comparison
              )}
            </strong>

            <details>
              <summary>{t(
                'Inspect blocked execution record',
                '查看被阻止的执行记录'
              )}</summary>
              <pre>{JSON.stringify(
                {
                  analysis: analysisBlocked ? analysis : null,
                  comparison: comparisonBlocked ? comparison : null
                },
                null, 2
              )}</pre>
            </details>
          </section>
        )}

        <div hidden={activePanel !== 'decision'}>

      <section className="guided-question">
        <span>{t('STEP 01 / CONTEXT', '步骤 01 / 适用条件')}</span>
        <h2>{t(
          'Does this knowledge apply to you?',
          '这条知识是否适用于你？'
        )}</h2>
        <p>{t(
          'Choose the knowledge version and answer the context questions below. Leave an answer unspecified if you do not know it.',
          '选择知识版本并回答下方的条件问题。不确定的条件可以保留为未指定。'
        )}</p>
        <small>{t(
          'The engine may ask for clarification rather than assume missing information.',
          '系统可能要求进一步确认，而不是直接假设缺失信息。'
        )}</small>
      </section>



      <div className="studio-kicker">
        {t('ATGR / LIVE INVESTIGATION', 'ATGR / 实时知识调查')}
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
              {versions.map(v => <option key={v} value={v}>{knowledgeStatus(v, zh)}</option>)}
            </select>
          </label>

          {attributes.map(([name, values]) => (
            <label key={name}>
              {knowledgeStatus(name, zh)}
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
                  <option key={i} value={i}>{knowledgeStatus(value, zh)}</option>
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
          {t('Check applicability', '检查是否适用')}
        </button>
      </fieldset>

      {analysis && !analysisBlocked && (
        <>
          <div className="live-result">
            <small>{knowledgeStatus(analysis.status, zh)}</small>
            <h3>{analysis.status === 'ASK'
              ? t('Clarification required', '需要补充信息')
              : analysis.candidate != null
                ? knowledgeStatus(analysis.candidate, zh)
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
              <small>{t('bits', '比特')}</small>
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



          <h3>{t('Compatible contexts', '兼容上下文')}</h3>

          <div className="live-granules">
            {contexts.map((context, i) => (
              <article key={i} data-outcome={show(obj(context).outcome)}>
                <strong>{knowledgeStatus(obj(context).outcome, zh)}</strong>
                {Object.entries(obj(context))
                  .filter(([key]) => key !== 'outcome')
                  .map(([key, value]) => (
                    <small key={key}>{knowledgeStatus(key, zh)}: {knowledgeStatus(value, zh)}</small>
                  ))}
              </article>
            ))}
          </div>

          {Object.keys(gains).length > 0 && (
            <section>
              <h3>{t('Information gain', '信息增益')}</h3>
              {Object.entries(gains).map(([key, value]) => (
                <div className="live-gain" key={key}>
                  <span>{knowledgeStatus(key, zh)}</span>
                  <meter min={0}
                    max={Math.max(1, Number(inspection.entropy) || 1)}
                    value={typeof value === 'number' ? value : 0}/>
                  <strong>{show(value)} {t('bits', '比特')}</strong>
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


      {executableAnalysis && (
        <div className="guided-next">
          <div>
            <strong>{t(
              'Want to understand the change?',
              '想了解知识如何变化？'
            )}</strong>
            <p>{t(
              'Compare the same circumstances across two knowledge versions.',
              '在相同条件下比较两个知识版本。'
            )}</p>
          </div>
          <button
            type="button"
            className="studio-primary"
            onClick={() => setActivePanel('dna')}
          >
            {t('Compare versions →', '比较知识版本 →')}
          </button>
        </div>
      )}

      <AdvancedDisclosure zh={zh}>
<ScientificObservatory
            analysis={executableAnalysis}
            comparison={executableComparison}
            latestExecution={latestExecution}
            zh={zh}
          />
</AdvancedDisclosure>

</div>

      <div hidden={activePanel !== 'dna'}>

      <section className="guided-question">
        <span>{t('STEP 02 / TIME', '步骤 02 / 时间')}</span>
        <h2>{t(
          'What changed over time?',
          '知识随时间发生了什么变化？'
        )}</h2>
        <p>{t(
          'Select an earlier and later version. Your chosen circumstances stay the same, so you can isolate recorded changes in knowledge.',
          '选择早期和后期版本。保持已选条件不变，以观察知识记录中的变化。'
        )}</p>
      </section>


      <div className="v9-context-summary">
        <strong>{t('Shared contextual facts', '共享上下文条件')}</strong>
        <span>
          {Object.keys(facts).length
            ? JSON.stringify(facts)
            : t('No specified facts', '尚未指定条件')}
        </span>
        <button
          type="button"
          className="studio-secondary"
          onClick={() => setActivePanel('decision')}
        >
          {t('Edit context', '编辑条件')}
        </button>
      </div>

      <div className="studio-kicker live-section-title">
        {t('KNOWLEDGE TIME MACHINE', '知识时光机')}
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
              {versions.map(v => <option key={v} value={v}>{knowledgeStatus(v, zh)}</option>)}
            </select>
          </label>
          <label>
            {t('Later version', '后期版本')}
            <select value={after} onChange={e => {
              setAfter(e.target.value)
              setComparison(null)
            }}>
              {versions.map(v => <option key={v} value={v}>{knowledgeStatus(v, zh)}</option>)}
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

      {comparison && !comparisonBlocked && (
        <>
          <div className="live-metrics">
            <div>
              <small>{knowledgeStatus(before, zh)}</small>
              <strong>{knowledgeStatus(earlier.candidate ?? earlier.status, zh)}</strong>
              <small>{entropy(earlier)} {t('bits', '比特')}</small>
            </div>
            <div>
              <small>{knowledgeStatus(after, zh)}</small>
              <strong>{knowledgeStatus(later.candidate ?? later.status, zh)}</strong>
              <small>{entropy(later)} {t('bits', '比特')}</small>
            </div>
          </div>

          <KnowledgeDNA
            comparison={comparison}
            zh={zh}
          />

          <div className="live-controls">
            <article className="live-change">
              <small>{t('Model-redundant questions', '模型内冗余问题')}</small>
              <strong>{show(comparison.model_removed_questions)}</strong>
            </article>
            <article className="live-change">
              <small>{t('Model-emerged questions', '模型内新增问题')}</small>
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
            {' '}{knowledgeStatus(comparison.operational_question_elimination, zh)}
          </div>

          <details>
            <summary>{t('Full Knowledge DNA response', '完整知识DNA响应')}</summary>
            <pre>{JSON.stringify(comparison, null, 2)}</pre>
          </details>
        </>
      )}


      <div className="guided-forward">
        <button
          type="button"
          className="studio-secondary"
          onClick={() => setActivePanel('evidence')}
        >
          {t('Continue to evidence →', '继续检查证据 →')}
        </button>
      </div>
</div>

      <div hidden={activePanel !== 'evidence'}>

      <section className="guided-question">
        <span>{t('STEP 03 / EVIDENCE', '步骤 03 / 证据')}</span>
        <h2>{t(
          'What supports this conclusion?',
          '什么证据支持这个结论？'
        )}</h2>
        <p>{t(
          'Inspect verification results and unresolved evidence requirements. A model-supported answer is not automatically a verified fact.',
          '检查验证结果和尚未解决的证据要求。模型支持的答案并不自动等同于已验证事实。'
        )}</p>
      </section>


        {executableAnalysis ? (
          <EvidenceLab analysis={executableAnalysis} zh={zh}/>
        ) : (
          <div className="v9-empty">
            <h3>{t('Evidence Lab', '证据实验室')}</h3>
            <p>{t(
              'Run a contextual analysis to inspect its verification results.',
              '请先执行上下文分析，再检查验证结果。'
            )}</p>
            <button
              type="button"
              className="studio-primary"
              onClick={() => setActivePanel('decision')}
            >
              {t('Go to Decision Space', '进入动态决策空间')}
            </button>
          </div>
        )}


      <div className="guided-forward">
        <button
          type="button"
          className="studio-secondary"
          onClick={() => setActivePanel('passport')}
        >
          {t('Save your investigation →', '保存调查记录 →')}
        </button>
      </div>
</div>

      <div hidden={activePanel !== 'passport'}>

      <section className="guided-question">
        <span>{t('STEP 04 / RECORD', '步骤 04 / 记录')}</span>
        <h2>{t(
          'Keep a traceable record.',
          '保存可追溯的调查记录。'
        )}</h2>
        <p>{t(
          'Your Knowledge Passport preserves the model, sources, reasoning results and verification limits.',
          '知识护照保存模型、证据来源、推理结果及验证边界。'
        )}</p>
      </section>


      <div className="studio-actions">
        <button type="button" className="studio-secondary"
          disabled={busy || retrieval !== null || persistentId !== null}
          onClick={() => run('register')}>
          {t('Save to knowledge library', '保存到知识库')}
        </button>
      </div>

      {registration && (
        <>
          <div className="studio-notice">
            {knowledgeStatus(registration.status, zh)}
            {' · '}{show(registration.model_id)}
          </div>

          <PersistentIntegrity
            record={registration}
            zh={zh}
          />
        </>
      )}



      {retrieval && (
        <RestoredEvidence retrieval={retrieval} zh={zh}/>
      )}

      <KnowledgePassport
        latestExecution={latestExecution}
        retrieval={retrieval}
        provenance={provenance}
        model={model}
        analysis={analysis}
        comparison={comparison}
        registration={registration}
        zh={zh}
      />

      </div>
      </main>
      </div>

      <details className="v9-model-inspection">
        <summary>
          {t('05 / Living Knowledge Graph', '05 / 动态知识图谱')}
        </summary>

        <div className="studio-notice">
          {t(
            'Model structure and retrieved evidence are historical records. Live reasoning nodes represent only retained execution results.',
            '模型结构与已恢复证据属于历史记录。实时推理节点仅表示当前保留的执行结果。'
          )}
          {isExecutionBlocked(latestExecution) && (
            <p><strong>{t(
              'Execution blocked: no new reasoning measurements are displayed.',
              '执行已阻止：不显示新的推理测量结果。'
            )}</strong></p>
          )}
        </div>

        <LivingKnowledgeGraph
          retrieval={retrieval}
          model={model}
          provenance={provenance}
          analysis={executableAnalysis}
          comparison={executableComparison}
          registration={registration}
          zh={zh}
        />
      </details>

    </section>
  )
}
