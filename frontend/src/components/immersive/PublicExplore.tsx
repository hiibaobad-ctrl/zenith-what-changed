import { useState } from 'react'
import { motion, AnimatePresence, useReducedMotion } from 'framer-motion'
import {
  ArrowRight, ArrowUpRight, Sparkles,
  RotateCcw, CircleHelp, Clock3,
  FileText, Atom, CheckCircle2
} from 'lucide-react'

import evidenceRaw from '../../data/beijing_evidence.json?raw'
import { evidenceText } from '../../utils/evidenceI18n'

type Evidence = {
  source_id: string
  quote: string
}

type HistoricalRecord = {
  application_date: string
  loan_type: string
  classification: string
  evidence: Evidence[]
}

const dataset = JSON.parse(evidenceRaw.trim()) as {
  sources: Record<string, {title: string; url: string}>
  results: HistoricalRecord[]
}

function safeUrl(value: string) {
  const url =
    value.match(/\((https:\/\/[^)]+)\)/)?.[1] ?? value

  return url.startsWith('https://') ? url : '#'
}

export default function PublicExplore({
  zh,
  onResearch
}: {
  zh: boolean
  onResearch: () => void
}) {
  const t = (en: string, cn: string) => zh ? cn : en
  const reduced = useReducedMotion()

  const [stage, setStage] = useState(0)
  const [loan, setLoan] = useState('')
  const [showSources, setShowSources] = useState(false)

  const earlier = dataset.results.find(record =>
    record.application_date === '2023-09-15' &&
    record.loan_type === loan
  )

  const later = dataset.results.find(record =>
    record.application_date === '2023-11-02' &&
    record.loan_type === loan
  )

  const changed = Boolean(
    earlier && later &&
    earlier.classification !== later.classification
  )

  function classification(record?: HistoricalRecord) {
    if (!record) {
      return t('Insufficient recorded evidence', '已记录证据不足')
    }

    if (record.classification === 'first-home treatment') {
      return t('First-home treatment', '首套住房认定')
    }

    if (record.classification === 'second-home treatment') {
      return t('Second-home treatment', '二套住房认定')
    }

    return record.classification
  }

  function reset() {
    setStage(0)
    setLoan('')
    setShowSources(false)
  }

  const steps = [
    t('Discover', '发现'),
    t('Your context', '适用条件'),
    t('What changed?', '知识变化')
  ]

  return (
    <section className="public-explore">

      <header className="public-intro">
        <small>ZENITH / 改观</small>

        <h2>{t(
          'Good answers deserve a second look.',
          '好答案，值得重新审视。'
        )}</h2>

        <p>{t(
          'Explore how the same question can have a different answer when knowledge changes.',
          '探索知识变化如何让同一个问题产生不同的答案。'
        )}</p>
      </header>

      <div className="public-progress">
        {steps.map((label, i) => (
          <div
            key={label}
            className={i === stage
              ? 'current'
              : i < stage ? 'completed' : ''}
          >
            <span>
              {i < stage
                ? <CheckCircle2 size={17}/>
                : `0${i + 1}`}
            </span>
            {label}
          </div>
        ))}
      </div>

      <div className="public-split">

        <article className="public-original">

          <div className="public-kicker">
            <Clock3 size={16}/>
            {t('HISTORICAL EXAMPLE', '历史案例')}
          </div>

          <h3>{t(
            'Can the same household receive a different housing classification?',
            '同一个家庭会获得不同的住房认定吗？'
          )}</h3>

          <p>{t(
            'Beijing housing loan policy · September–November 2023',
            '北京住房贷款政策 · 2023年9月至11月'
          )}</p>

          <div className="public-circumstances">
            <div>
              <strong>0</strong>
              <span>{t('Beijing homes', '北京住房')}</span>
            </div>

            <div>
              <strong>1</strong>
              <span>{t('Commercial loan record', '商业贷款记录')}</span>
            </div>

            <div>
              <strong>0</strong>
              <span>{t('Provident fund loans', '公积金贷款记录')}</span>
            </div>
          </div>

          {stage > 0 && loan && (
            <div className="public-selected">
              {t('Selected category:', '已选贷款类型：')}{' '}
              {loan === 'commercial'
                ? t('Commercial mortgage', '商业住房贷款')
                : t('Provident fund', '住房公积金贷款')}
            </div>
          )}

          <small className="public-boundary">
            {t(
              'Prepared historical case. Not current mortgage advice.',
              '预设历史案例，不构成当前住房贷款建议。'
            )}
          </small>

        </article>

        <div className="public-response" aria-live="polite">

          <AnimatePresence mode="wait" initial={false}>

            {stage === 0 && (
              <motion.div
                key="start"
                className="public-start"
                initial={reduced ? false : {opacity:0,y:14}}
                animate={{opacity:1,y:0}}
                exit={{opacity:0}}
              >
                <div
                  className="public-orb"
                  aria-hidden="true"
                >
                  <i/><i/><i/>
                  <Sparkles size={46}/>
                </div>

                <h3>{t(
                  'What has changed?',
                  '发生了什么变化？'
                )}</h3>

                <p>{t(
                  'Find out which conditions affect the answer.',
                  '发现哪些条件会影响答案。'
                )}</p>

                <button
                  type="button"
                  className="public-primary"
                  onClick={() => setStage(1)}
                >
                  {t('What Changed?', '改观一下')}
                  <ArrowRight size={19}/>
                </button>
              </motion.div>
            )}

            {stage === 1 && (
              <motion.div
                key="clarify"
                className="public-clarification"
                initial={reduced ? false : {opacity:0,y:14}}
                animate={{opacity:1,y:0}}
                exit={{opacity:0}}
              >
                <CircleHelp size={34}/>

                <small>{t(
                  'ONE DETAIL MATTERS',
                  '一个关键条件'
                )}</small>

                <h3>{t(
                  'Which loan category applies?',
                  '请选择适用的贷款类型。'
                )}</h3>

                <p>{t(
                  'Different loan categories can produce different historical conclusions.',
                  '不同贷款类型可能产生不同的历史结论。'
                )}</p>

                <div className="public-options">
                  {[
                    ['commercial',
                      t('Commercial mortgage', '商业住房贷款')],
                    ['provident_fund',
                      t('Housing provident fund', '住房公积金贷款')]
                  ].map(([value, label]) => (
                    <button
                      key={value}
                      type="button"
                      aria-pressed={loan === value}
                      onClick={() => setLoan(value)}
                    >
                      {label}
                    </button>
                  ))}
                </div>

                <button
                  type="button"
                  disabled={!loan}
                  className="public-primary"
                  onClick={() => setStage(2)}
                >
                  {t('Discover the difference', '发现变化')}
                  <ArrowRight size={18}/>
                </button>
              </motion.div>
            )}

            {stage === 2 && (
              <motion.div
                key="result"
                className="public-result"
                initial={reduced ? false : {opacity:0,y:14}}
                animate={{opacity:1,y:0}}
                exit={{opacity:0}}
              >
                <small>{t(
                  'YOUR HISTORICAL COMPARISON',
                  '你的历史比较结果'
                )}</small>

                <h3>{changed
                  ? t(
                    'Same circumstances. Different answer.',
                    '相同条件，不同答案。'
                  )
                  : earlier && later
                    ? t(
                      'The recorded outcome stayed the same.',
                      '记录中的结论保持不变。'
                    )
                    : t(
                      'More evidence is needed.',
                      '需要更多证据。'
                    )}
                </h3>

                <div className="public-results-grid">
                  {[
                    {date:'2023-09-15',record:earlier},
                    {date:'2023-11-02',record:later}
                  ].map(({date,record}) => (
                    <article
                      key={date}
                      data-available={Boolean(record)}
                    >
                      <small>{date}</small>
                      <strong>{classification(record)}</strong>
                    </article>
                  ))}
                </div>

                <div className="public-evolution">
                  <span>{t('Earlier', '早期')}</span>
                  <motion.i
                    initial={reduced ? false : {scaleX:0}}
                    animate={{scaleX:1}}
                  />
                  <span>{t('Later', '后期')}</span>
                </div>

                <button
                  type="button"
                  className="public-secondary"
                  aria-expanded={showSources}
                  onClick={() =>
                    setShowSources(value => !value)
                  }
                >
                  <FileText size={18}/>
                  {showSources
                    ? t('Hide evidence', '收起证据')
                    : t('Why did this happen?', '为什么会发生变化？')}
                </button>

                <button
                  type="button"
                  className="public-reset"
                  onClick={reset}
                >
                  <RotateCcw size={15}/>
                  {t('Try another context', '尝试其他条件')}
                </button>

              </motion.div>
            )}

          </AnimatePresence>

        </div>
      </div>

      {stage === 2 && showSources && (
        <motion.section
          className="public-source-list"
          initial={reduced ? false : {opacity:0,y:12}}
          animate={{opacity:1,y:0}}
        >
          <h3>{t(
            'Evidence behind the answer',
            '答案背后的证据'
          )}</h3>

          {[earlier,later].map((record, index) => (
            <article
              key={index}
              className="public-source-record"
            >
              <h4>{index === 0
                ? '2023-09-15'
                : '2023-11-02'}</h4>

              {!record && (
                <p>{t(
                  'No matching historical record.',
                  '没有匹配的历史记录。'
                )}</p>
              )}

              {record?.evidence.map((item,i) => {
                const source = dataset.sources[item.source_id]

                return (
                  <div key={i}>
                    <blockquote>{item.quote}</blockquote>

                    {source && (
                      <a
                        href={safeUrl(source.url)}
                        target="_blank"
                        rel="noreferrer"
                      >
                        {evidenceText(source.title,zh)}
                        <ArrowUpRight size={15}/>
                      </a>
                    )}
                  </div>
                )
              })}
            </article>
          ))}

          <small className="public-boundary">
            {t(
              'These are saved historical evidence records, not an independent live fact-check.',
              '这些是已保存的历史证据记录，不是实时独立事实核验。'
            )}
          </small>
        </motion.section>
      )}

      <footer className="public-research-entry">
        <div>
          <Atom size={26}/>
          <div>
            <strong>{t(
              'Curious about the science?',
              '想深入了解科学原理？'
            )}</strong>

            <p>{t(
              'Explore your own sources, mathematical reasoning and the complete 3D knowledge graph.',
              '探索自己的证据、数学推理和完整三维知识图谱。'
            )}</p>
          </div>
        </div>

        <button
          type="button"
          className="public-secondary"
          onClick={onResearch}
        >
          {t('Open Research Studio', '进入研究工作室')}
          <ArrowUpRight size={17}/>
        </button>
      </footer>

    </section>
  )
}
