import { buildConstructionProvenance } from '../../utils/constructionProvenance'
import BackendModelInspector from '../models/BackendModelInspector'
import KnowledgeLibrary from './KnowledgeLibrary'
import LiveInvestigation from '../intelligence/LiveInvestigation'
import { useSessionState } from '../../hooks/useSessionState'
import KnowledgeGateway from './KnowledgeGateway'
import ModelReview from '../models/ModelReview'
import './studio.css'

type Obj = Record<string, unknown>
type Stage = 'gateway' | 'review' | 'constructed'

export default function InvestigationStudio({
  zh
}: {
  zh: boolean
}) {
  const t = (en: string, cn: string) => zh ? cn : en

  const [stage, setStage] = useSessionState<Stage>('zenith.v7.stage', 'gateway')
  const [input, setInput] = useSessionState<Obj>('zenith.v7.input', {})
  const [proposal, setProposal] = useSessionState<Obj | null>('zenith.v7.proposal', null)
  const [constructed, setConstructed] = useSessionState<Obj | null>('zenith.v7.constructed', null)

  function reset() {
    setStage('gateway')
    setInput({})
    setProposal(null)
    setConstructed(null)
  }

  return (
    <section className="studio-shell">
      <header className="studio-header">
        <div>
          <div className="studio-kicker">
            {t("WHAT CHANGED / RESEARCH WORKSPACE", "改观 / 研究工作空间")}
          </div>
          <h2> {t('Investigation Studio', '知识调查工作室')} </h2>
        </div>

        <span className="studio-tag">
          {t("NEURAL + SYMBOLIC", "神经网络与符号推理")}
        </span>
      </header>

      <nav className="studio-steps" aria-label={t('Investigation stages', '知识调查阶段')}>
        <span className={stage === 'gateway' ? 'active' : ''}>
          01 {t('Sources', '证据')}
        </span>
        <span className={stage === 'review' ? 'active' : ''}>
          02 {t('Review', '审查')}
        </span>
        <span className={stage === 'constructed' ? 'active' : ''}>
          03 {t('Model', '模型')}
        </span>
      </nav>

      {stage === 'gateway' && (
        <KnowledgeLibrary
          zh={zh}
          onLoad={response => {
            const model = response.model as Obj
            setInput({ claim: model.claim })
            setProposal(null)
            setConstructed(response)
            setStage('constructed')
          }}
        />
      )}

      {stage === 'gateway' && (
        <KnowledgeGateway
          zh={zh}
          onProposal={(response, original) => {
            setInput(original)
            setProposal(response)
            setConstructed(null)
            setStage('review')
          }}
          onManual={original => {
            setInput(original)
            setProposal(null)
            setConstructed(null)
            setStage('review')
          }}
        />
      )}

      {stage === 'review' && (
        <ModelReview
          zh={zh}
          input={input}
          proposal={proposal}
          onBack={reset}
          onConstructed={response => {
            setConstructed(response)
            setStage('constructed')
          }}
        />
      )}

      {stage === 'constructed' && constructed && (
        <section>
          <div className="studio-kicker">
            {constructed.status === 'MODEL_RETRIEVED' ? t('03 / RESTORED KNOWLEDGE MODEL', '03 / 已恢复知识模型') : t('03 / SYMBOLIC KNOWLEDGE COMPILER', '03 / 符号知识编译器')}
          </div>

          <h2>{t('Constructed model', '已构建知识模型')}</h2>

          <div className="studio-notice">
            {t(
              'Model construction completed. Factual verification is not automatically established.',
              '知识模型构建完成，但不代表事实已自动验证。'
            )}
          </div>

          <p>{String(input.claim ?? '')}</p>


          <details className="v9-model-inspection">
            <summary>
              {t(
                'Technical model inspection',
                '技术知识模型检查'
              )}
            </summary>

            <div className="v9-inspector-body">
              <BackendModelInspector
              zh={zh}
              response={constructed}
            />
            </div>
          </details>

            <LiveInvestigation
              model={constructed.model as Obj}
              retrieval={
                constructed.status === 'MODEL_RETRIEVED'
                  ? constructed
                  : null
              }
              provenance={buildConstructionProvenance(
                input, proposal, constructed
              )}
              zh={zh}
            />

          <details>
            <summary>{t('Model definition', '模型定义')}</summary>
            <pre>
              {JSON.stringify(constructed.model, null, 2)}
            </pre>
          </details>

          <details>
            <summary>{t('Full backend response', '完整后端响应')}</summary>
            <pre>{JSON.stringify(constructed, null, 2)}</pre>
          </details>

          <div className="studio-actions">
            <button
              type="button"
              className="studio-secondary"
              disabled={constructed.status === 'MODEL_RETRIEVED'}
              onClick={() => setStage('review')}
            >
              {t('Review model again', '重新审查模型')}
            </button>

            <button
              type="button"
              className="studio-primary"
              onClick={reset}
            >
              {t('New investigation', '新建调查')}
            </button>
          </div>
        </section>
      )}
    </section>
  )
}
