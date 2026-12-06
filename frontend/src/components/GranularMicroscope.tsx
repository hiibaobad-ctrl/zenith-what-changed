import { Layers, MinusCircle, GitCompareArrows } from 'lucide-react'

interface Props {
  lostAttributes?: string[]
  removedQuestions?: string[]
  beforeCount?: number
  afterCount?: number
  zh?: boolean
}

export default function GranularMicroscope({
  lostAttributes,
  removedQuestions,
  beforeCount,
  afterCount,
  zh = false
}: Props) {
  const t = (en: string, cn: string) => zh ? cn : en

  const hasData =
    lostAttributes !== undefined ||
    removedQuestions !== undefined

  const validCounts =
    typeof beforeCount === 'number' &&
    typeof afterCount === 'number' &&
    beforeCount > 0 &&
    afterCount >= 0 &&
    afterCount <= beforeCount

  const reduction = validCounts
    ? ((beforeCount! - afterCount!) / beforeCount!) * 100
    : null

  return (
    <section className="panel microscope">
      <div className="eyebrow">
        {t("ATGR / GRANULAR COMPUTING", "ATGR / 粒计算")}
      </div>

      <div className="scientific-heading">
        <Layers size={26}/>
        <h2>{t('Granular Microscope', '粒计算显微镜')}</h2>
      </div>

      <p>{t(
        'Explore how knowledge evolution changes the information required for a decision.',
        '探索知识演化如何改变决策所需的信息。'
      )}</p>

      {!hasData ? (
        <div className="engine-pending">
          <GitCompareArrows size={30}/>
          <h3>{t('Awaiting comparison results', '等待对比分析结果')}</h3>
          <p>{t(
            'Attribute reduction will appear when the ATGR comparison engine returns its results.',
            'ATGR 对比引擎返回结果后，将显示属性约简信息。'
          )}</p>
        </div>
      ) : (
        <>
          <div className="science-metrics">
            <div>
              <span>{t('Lost core attributes', '减少的核心属性')}</span>
              <strong>{lostAttributes?.length ?? '—'}</strong>
            </div>
            <div>
              <span>{t('Removed questions', '减少的问题')}</span>
              <strong>{removedQuestions?.length ?? '—'}</strong>
            </div>
            <div>
              <span>{t('Attribute count reduction', '属性数量约简率')}</span>
              <strong>
                {reduction === null
                  ? '—'
                  : `${reduction.toFixed(1)}%`}
              </strong>
            </div>
          </div>

          <h3>{t('Changed information requirements', '信息需求变化')}</h3>

          {lostAttributes?.map((attribute, i) => (
            <div className="reduction-item" key={i}>
              <MinusCircle size={18}/>
              <span>{attribute}</span>
            </div>
          ))}

          {lostAttributes?.length === 0 &&
            <p>{t('No lost core attributes reported', '未报告减少的核心属性')}</p>}

          <h3>{t('Mathematical question reduction', '数学问题约简')}</h3>

          {removedQuestions?.map((question, i) => (
            <div className="reduction-item" key={i}>
              <MinusCircle size={18}/>
              <span>{question}</span>
            </div>
          ))}

          {removedQuestions?.length === 0 &&
            <p>{t('No removed questions reported', '未报告减少的问题')}</p>}

          {validCounts && (
            <div className="reduction-chart">
              <label>{t('Earlier state', '历史状态')} — {beforeCount}</label>
              <div className="reduction-track">
                <div style={{ width: '100%' }}/>
              </div>

              <label>{t('Updated state', '更新状态')} — {afterCount}</label>
              <div className="reduction-track">
                <div style={{
                  width: `${afterCount! / beforeCount! * 100}%`
                }}/>
              </div>
            </div>
          )}
        </>
      )}
    </section>
  )
}
