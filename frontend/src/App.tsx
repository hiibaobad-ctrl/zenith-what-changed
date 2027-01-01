import PublicExplore from './components/immersive/PublicExplore'
import ExperienceMode from './components/immersive/ExperienceMode'
import ThemeSwitcher from './components/immersive/ThemeSwitcher'
import PageTransition from './components/immersive/PageTransition'
import ExperienceGuide, { experience } from './components/immersive/ExperienceGuide'
import { motion, useReducedMotion } from 'framer-motion'
import ImmersiveHero from './components/immersive/ImmersiveHero'
import EvidenceQuote from './components/EvidenceQuote'
import { evidenceText } from './utils/evidenceI18n'
import InvestigationStudio from './components/studio/InvestigationStudio'
import KnowledgeInput from "./components/KnowledgeInput"
import HistoricalVerification from './components/HistoricalVerification'
import { useEffect, useState } from 'react'
import {
  ArrowUpRight, ArrowRight, ArrowLeft, Globe,
  BookOpen, GitCompareArrows, ShieldCheck,
  CalendarDays, RotateCcw, Layers, Info, CheckCircle, CircleHelp
} from 'lucide-react'
import ReasoningCanvas from './components/ReasoningCanvas'
import BackendStatus from './components/BackendStatus'
import evidenceRaw from './data/beijing_evidence.json?raw'
import demoRaw from './data/beijing_demo.json?raw'
import './App.css'
import './workspace.css'
import './final-design.css'

type View = 'discover' | 'studio' | 'compare' | 'verify'
type Source = { title: string; url: string }
type Evidence = { source_id: string; quote: string }
type Result = {
  application_date: string
  loan_type: string
  classification: string
  evidence: Evidence[]
}

const data = JSON.parse(evidenceRaw.trim()) as {
  sources: Record<string, Source>
  results: Result[]
}

const demo = JSON.parse(demoRaw.trim())

function cleanUrl(value: string): string {
  const url = value.match(/\((https:\/\/[^)]+)\)/)?.[1] ?? value
  return url.startsWith('https://') ? url : '#'
}

export default function App() {
  const reducedMotion = useReducedMotion()

  const [zh, setZh] = useState(() => {
    try {
      return localStorage.getItem('zenith.language') !== 'en'
    } catch {
      return true
    }
  })

  useEffect(() => {
    document.documentElement.lang = zh ? 'zh-CN' : 'en'

    try {
      localStorage.setItem(
        'zenith.language',
        zh ? 'zh-CN' : 'en'
      )
    } catch {
      // Language remains available without browser storage.
    }
  }, [zh])
  const [view, setView] = useState<View>('discover')

  const [interfaceMode, setInterfaceMode] =
    useState<'guided' | 'research'>(() => {
      try {
        return localStorage.getItem('zenith-experience')
          === 'research' ? 'research' : 'guided'
      } catch {
        return 'guided'
      }
    })

  function switchInterface(mode: 'guided' | 'research') {
    setInterfaceMode(mode)

    try {
      localStorage.setItem('zenith-experience', mode)
    } catch {
      // Storage is optional.
    }

    window.dispatchEvent(
      new Event('zenith-interface-sync')
    )

    setView('discover')

    if (!reducedMotion) {
      setPageTransition({
        id: performance.now(),
        target: 'discover'
      })
    }

    window.scrollTo({
      top: 0,
      behavior: 'instant'
    })
  }


  const [pageTransition, setPageTransition] =
    useState<{ id: number; target: View } | null>(null)

  const [date, setDate] = useState('2023-09-15')
  const [loan, setLoan] = useState('provident_fund')
  const [excluded, setExcluded] = useState<string[]>([])
  const [grain, setGrain] = useState('claim')

  const t = (en: string, cn: string) => zh ? cn : en

  function navigate(next: View) {
    if (next === view) return

    if (!reducedMotion) {
      setPageTransition({
        id: performance.now(),
        target: next
      })
    }

    setView(next)
    window.scrollTo({
      top: 0,
      behavior: 'instant'
    })
  }

  const result = data.results.find(
    r => r.application_date === date && r.loan_type === loan
  )

  const sourceIds = [...new Set(
    result?.evidence.map(e => e.source_id) ?? []
  )]

  const supported = Boolean(result) &&
    sourceIds.length > 0 &&
    sourceIds.every(id => !excluded.includes(id))

  function classification(record?: Result) {
    if (!loan) return t('Clarification required', '需要进一步确认')
    if (!record) return t('Not covered by dataset', '数据集未覆盖')
    if (record.classification === 'first-home treatment')
      return t('First-home treatment', '首套住房认定')
    if (record.classification === 'second-home treatment')
      return t('Second-home treatment', '二套住房认定')
    return record.classification
  }

  const outcome = !supported && loan
    ? t('Insufficient evidence', '证据不足')
    : classification(result)

  const earlier = data.results.find(
    r => r.application_date === '2023-09-15' &&
      r.loan_type === loan
  )

  const later = data.results.find(
    r => r.application_date === '2023-11-02' &&
      r.loan_type === loan
  )

  const changed = earlier && later
    ? earlier.classification !== later.classification
    : undefined

  function resetChallenge() {
    setExcluded([])
  }

  function toggleSource(id: string) {
    setExcluded(prev => prev.includes(id)
      ? prev.filter(item => item !== id)
      : [...prev, id])
  }

  const researchNavigation = [
    {
      id: 'discover' as View,
      label: t('Home', '首页'),
      icon: BookOpen
    },
    {
      id: 'studio' as View,
      label: t('Investigate', '知识调查'),
      icon: Layers
    },
    {
      id: 'compare' as View,
      label: t('Time Machine', '知识时光机'),
      icon: GitCompareArrows
    },
    {
      id: 'verify' as View,
      label: t('Evidence Explorer', '证据探索'),
      icon: ShieldCheck
    }
  ]


  const publicNavigation = [
    {
      id: 'discover' as View,
      label: t('Home', '首页'),
      icon: BookOpen
    },
    {
      id: 'studio' as View,
      label: t('Ask a question', '提出问题'),
      icon: CircleHelp
    },
    {
      id: 'compare' as View,
      label: t('Discover changes', '发现变化'),
      icon: GitCompareArrows
    }
  ]

  const navigation = interfaceMode === 'guided'
    ? publicNavigation
    : researchNavigation

  return (
    <div
      className="product v14-product"
      data-interface={interfaceMode}
    >


      {pageTransition && !reducedMotion && (
        <PageTransition
          key={pageTransition.id}
          title={zh
            ? experience[pageTransition.target].cn
            : experience[pageTransition.target].en}
          subtitle={zh
            ? experience[pageTransition.target].subtitleCn
            : experience[pageTransition.target].subtitle}
          onComplete={()=>setPageTransition(current =>
            current?.id === pageTransition.id
              ? null : current
          )}
        />
      )}

      <header className="product-header">
        <div className="header-inner">
          <ThemeSwitcher zh={zh}/>
          <ExperienceMode
            zh={zh}
            onModeChange={switchInterface}
          />
          <button className="wordmark"
            onClick={() => navigate('discover')}>
            <strong>改观<span>.</span></strong>
            <small>WHAT CHANGED?</small>
          </button>

          <nav
            className="product-nav"
            data-interface={interfaceMode}
          >
            {navigation.map(item => (
              <button
                key={item.id}
                className={view === item.id ? 'active' : ''}
                aria-current={view === item.id ? 'page' : undefined}
                onClick={() => navigate(item.id)}
              >

                {view === item.id && (
                  <motion.span
                    className="zenith-nav-indicator"
                    layoutId="zenith-navigation"
                    transition={{
                      type: 'spring',
                      stiffness: 320,
                      damping: 30
                    }}
                  />
                )}
                <item.icon size={17}/>
                {item.label}
              </button>
            ))}
          </nav>

          <div className="header-actions">
            <button className="language-button"
              onClick={() => setZh(!zh)}>
              <Globe size={16}/>
              {zh ? 'EN' : '中文'}
            </button>
          </div>
        </div>
      </header>

      <main className="product-main">
        <div className="product-meta">
          <span>{t('ZENITH / KNOWLEDGE INTELLIGENCE', 'ZENITH / 知识智能')}</span>
          <BackendStatus zh={zh}/>
        </div>


        <div
          className="public-interface-shell"
          hidden={interfaceMode !== 'guided'}
        >

          {interfaceMode === 'guided' && view === 'discover' && (
            <div className="view-content v14-route-enter">

              <ImmersiveHero
                zh={zh}
                onInvestigate={() => navigate('studio')}
                onCompare={() => navigate('compare')}
              />

              <section className="public-home-intro">

                <small>改观 / WHAT CHANGED?</small>

                <h2>{t(
                  'Explore knowledge differently.',
                  '以不同方式探索知识。'
                )}</h2>

                <p>{t(
                  'Ask a question, understand the conditions and discover what has changed.',
                  '提出问题，理解适用条件，发现知识的变化。'
                )}</p>

                <div className="public-home-paths">

                  <button
                    className="public-home-path"
                    onClick={() => navigate('studio')}
                  >
                    <CircleHelp size={36}/>
                    <strong>{t(
                      'Ask a question',
                      '提出问题'
                    )}</strong>
                    <span>{t(
                      'Explore your own knowledge question.',
                      '探索你自己的知识问题。'
                    )}</span>
                    <ArrowRight size={20}/>
                  </button>

                  <button
                    className="public-home-path"
                    onClick={() => navigate('compare')}
                  >
                    <GitCompareArrows size={36}/>
                    <strong>{t(
                      'Discover what changed',
                      '发现知识变化'
                    )}</strong>
                    <span>{t(
                      'Try an interactive historical example.',
                      '体验交互式历史案例。'
                    )}</span>
                    <ArrowRight size={20}/>
                  </button>

                </div>

              </section>

            </div>
          )}

          <div
            className="public-question-page"
            hidden={view !== 'studio'}
          >
            <KnowledgeInput zh={zh} simple/>
          </div>

          <div
            className="public-comparison-page"
            hidden={view !== 'compare'}
          >
            <PublicExplore
              zh={zh}
              onResearch={() => switchInterface('research')}
            />
          </div>

        </div>

{interfaceMode === 'research' && view === 'discover' && (
          <div className="view-content v14-route-enter">
            <ImmersiveHero
              zh={zh}
              onInvestigate={() => navigate('studio')}
              onCompare={() => navigate('compare')}
            />








            <ExperienceGuide
              view="discover"
              zh={zh}
              navigate={navigate}
            />


            <div className="mode-notice">
              <Info size={16}/>
              {t(
                'Historical demonstration using saved evidence, not current mortgage advice.',
                '基于已保存证据的历史演示，不构成当前贷款建议。'
              )}
            </div>

            <section className="panel v9-entry-card">
              <div className="eyebrow">
                {t('LIVE KNOWLEDGE ENGINE', '实时知识引擎')}
              </div>

              <h2>{t(
                'Investigate your own knowledge',
                '探索你自己的知识'
              )}</h2>

              <p>{t(
                'Bring a claim and its sources. Construct a contextual knowledge model and investigate how it changes.',
                '提供知识主张及其来源，构建上下文知识模型并探索其演化过程。'
              )}</p>

              <button
                className="primary-action"
                onClick={() => navigate('studio')}
              >
                {t('Open Investigation Studio', '进入知识调查工作室')}
                <ArrowRight size={18}/>
              </button>
            </section>
            <details className="v9-advanced-entry">
              <summary>
                {t(
                  'Quick question — contextual reasoning',
                  '快速提问 — 上下文推理'
                )}
              </summary>
              <details className="public-source-list">
              <summary>{t(
                'Investigate your own question',
                '调查你自己的问题'
              )}</summary>
              <KnowledgeInput zh={zh}/>
            </details>
            </details>
            <div className="discover-grid">
              <section className="panel article-card">
                <div className="eyebrow">
                  {t('FEATURED CASE', '精选案例')}
                </div>
                <div className="article-icon">
                  <BookOpen size={28}/>
                </div>
                <h2>{t(
                  'Beijing housing policy',
                  '北京住房贷款政策'
                )}</h2>
                <p>{t(
                  'Can the same household receive different classifications when knowledge changes over time?',
                  '当政策随时间变化时，同一个家庭会获得不同的住房认定吗？'
                )}</p>

                <div className="article-tags">
                  <span>知乎 / ZHIHU</span>
                  <span>2021–2023</span>
                  <span>{t('Policy', '政策')}</span>
                </div>

                <a className="source-link"
                  href={cleanUrl(demo[0].original_answer)}
                  target="_blank" rel="noreferrer">
                  {t('Read original Zhihu answer', '阅读知乎原回答')}
                  <ArrowUpRight size={17}/>
                </a>
              </section>

              <section className="panel">
                <div className="eyebrow">
                  {t('YOUR CASE CONTEXT', '案例条件')}
                </div>
                <h2>{t('Explore the circumstances', '探索适用条件')}</h2>

                <div className="compact-metrics">
                  <div>
                    <strong>0</strong>
                    <small>{t('Beijing homes', '北京住房')}</small>
                  </div>
                  <div>
                    <strong>1</strong>
                    <small>{t('Commercial loans', '商业贷款记录')}</small>
                  </div>
                  <div>
                    <strong>0</strong>
                    <small>{t('Provident fund loans', '公积金贷款记录')}</small>
                  </div>
                </div>

                <label className="field">
                  {t('Loan category', '贷款类型')}
                  <select value={loan} onChange={e => {
                    setLoan(e.target.value)
                    resetChallenge()
                  }}>
                    <option value="">
                      {t('Not specified', '未指定')}
                    </option>
                    <option value="commercial">
                      {t('Commercial mortgage', '商业住房贷款')}
                    </option>
                    <option value="provident_fund">
                      {t('Provident fund', '住房公积金贷款')}
                    </option>
                  </select>
                </label>

                {!loan && (
                  <p className="clarification">
                    {t(
                      'Please specify which loan category applies.',
                      '请明确适用的贷款类型。'
                    )}
                  </p>
                )}

                <button className="primary-action"
                  onClick={() => navigate('compare')}>
                  {t('Compare historical states', '比较历史状态')}
                  <ArrowRight size={18}/>
                </button>
              </section>
            </div>

            <section className="panel">
              <div className="eyebrow">
                {t('KNOWLEDGE EVOLUTION', '知识演化')}
              </div>
              <h2>{t('A timeline of change', '变化的时间线')}</h2>
              <div className="timeline">
                <div><i/><strong>2021</strong>
                  <p>{t('Original Zhihu answer', '知乎原回答')}</p>
                </div>
                <div><i/><strong>{t('01 SEP 2023', '2023年9月1日')}</strong>
                  <p>{t('Commercial policy update', '商业贷款政策更新')}</p>
                </div>
                <div><i/><strong>{t('01 NOV 2023', '2023年11月1日')}</strong>
                  <p>{t('Provident fund update', '公积金政策更新')}</p>
                </div>
              </div>
            </section>
          </div>
        )}

        <motion.div
          hidden={interfaceMode !== 'research' || view !== 'studio'}
          className="view-content v9-studio-view"
          initial={false}
          animate={{
            opacity: view === 'studio' ? 1 : 0,
            y: view === 'studio' || reducedMotion ? 0 : 15
          }}
          transition={{
            duration: reducedMotion ? 0 : .45
          }}
        >

          {interfaceMode === 'research' && view === 'studio' && (
            <ExperienceGuide
              view="studio"
              zh={zh}
              navigate={navigate}
            />
          )}
          <InvestigationStudio zh={zh}/>
        </motion.div>

        {interfaceMode === 'research' && view === 'compare' && (
          <div className="view-content v14-route-enter">
            <ExperienceGuide view="compare" zh={zh} navigate={navigate}/>
            <div className="page-heading">
              <div className="eyebrow">
                {t('02 / TEMPORAL INTELLIGENCE', '02 / 时序智能')}
              </div>
              <h1>{t('See the difference.', '看见知识的变化。')}</h1>
              <p>{t(
                'Compare two historical states while keeping the household circumstances fixed.',
                '在家庭条件不变的情况下，比较两个历史状态。'
              )}</p>
            </div>

            <section className="panel comparison-controls">
              <label className="field">
                {t('Loan category', '贷款类型')}
                <select value={loan} onChange={e => {
                  setLoan(e.target.value)
                  resetChallenge()
                }}>
                  <option value="">{t('Not specified', '未指定')}</option>
                  <option value="commercial">
                    {t('Commercial mortgage', '商业住房贷款')}
                  </option>
                  <option value="provident_fund">
                    {t('Provident fund', '住房公积金贷款')}
                  </option>
                </select>
              </label>
              <span className="fixed-context">
                {t('Same illustrative household · Saved historical data',
                   '同一示例家庭 · 已保存历史数据')}
              </span>
            </section>

            <div className="difference-banner">
              <GitCompareArrows size={28}/>
              <div>
                <small>{t('THE KNOWLEDGE DIFFERENCE', '知识差异')}</small>
                <h2>{changed === undefined
                  ? t('Comparison incomplete', '对比数据不完整')
                  : changed
                  ? t('Same context. Different outcome.', '条件不变，结论不同。')
                  : t('No recorded outcome change', '未记录结论变化')}
                </h2>
              </div>
            </div>

            <div className="state-grid">
              {[earlier, later].map((record, i) => {
                const day = i === 0
                  ? '2023-09-15'
                  : '2023-11-02'
                return (
                  <article className="panel state-card" key={day}>
                    <div className="eyebrow">
                      {i === 0
                        ? t('EARLIER STATE', '历史状态')
                        : t('LATER STATE', '更新状态')}
                    </div>
                    <div className="state-date">
                      <CalendarDays size={20}/>
                      {day}
                    </div>
                    <div className={'state-result ' +
                      (!record ? 'unknown' :
                       record.classification === 'first-home treatment'
                       ? 'first' : 'second')}>
                      {classification(record)}
                    </div>

                    <div className="state-evidence">
                      {record?.evidence.map((e, index) => (
                        <div key={index}>
                          <EvidenceQuote quote={e.quote} zh={zh}/>
                          <a className="source-link"
                            href={cleanUrl(data.sources[e.source_id].url)}
                            target="_blank" rel="noreferrer">
                            {evidenceText(data.sources[e.source_id].title, zh)}
                            <ArrowUpRight size={13}/>
                          </a>
                        </div>
                      ))}
                      {!record && (
                        <p>{t(
                          'No recorded evidence for this combination.',
                          '此条件组合暂无已记录证据。'
                        )}</p>
                      )}
                    </div>

                    <button className="secondary-action"
                      onClick={() => {
                        setDate(day)
                        resetChallenge()
                        navigate('verify')
                      }}>
                      {t('Inspect evidence', '检查证据')}
                      <ArrowRight size={17}/>
                    </button>
                  </article>
                )
              })}
            </div>

                        <HistoricalVerification zh={zh}/>

            <section className="panel v9-engine-bridge">
              <div className="eyebrow">
                {t('KNOWLEDGE EVOLUTION', '知识演化')}
              </div>
              <h2>{t(
                'Explore the science behind knowledge change',
                '探索知识变化背后的科学原理'
              )}</h2>
              <p>{t(
                'Investigate decision entropy, granular refinement and temporal knowledge structures using the live engine.',
                '使用实时引擎探索决策熵、知识粒细化和时序知识结构。'
              )}</p>
              <button
                className="primary-action"
                onClick={() => navigate('studio')}
              >
                {t(
                  'Open scientific workspace',
                  '打开科学分析工作空间'
                )}
                <ArrowRight size={18}/>
              </button>
            </section>

            <div className="bottom-actions">
              <button onClick={() => navigate('discover')}>
                <ArrowLeft size={16}/>{t('Back', '返回')}
              </button>
              <button className="primary-action"
                onClick={() => navigate('verify')}>
                {t('Explore the evidence', '探索证据')}
                <ArrowRight size={18}/>
              </button>
            </div>
          </div>
        )}

        {interfaceMode === 'research' && view === 'verify' && (
          <div className="view-content v14-route-enter">
            <ExperienceGuide view="verify" zh={zh} navigate={navigate}/>
            <div className="page-heading">
              <div className="eyebrow">
                {t('03 / EVIDENCE INTELLIGENCE', '03 / 证据智能')}
              </div>
              <h1>{t('Trace the conclusion.', '追溯结论。')}</h1>
              <p>{t(
                'Inspect the evidence and understand the limits of the recorded conclusion.',
                '检查证据并理解已记录结论的局限性。'
              )}</p>
            </div>

            <section className="panel">
              <div className="controls">
                <label>
                  {t('Application date', '申请日期')}
                  <select value={date} onChange={e => {
                    setDate(e.target.value)
                    resetChallenge()
                  }}>
                    <option value="2023-09-15">2023-09-15</option>
                    <option value="2023-11-02">2023-11-02</option>
                  </select>
                </label>
                <label>
                  {t('Loan category', '贷款类型')}
                  <select value={loan} onChange={e => {
                    setLoan(e.target.value)
                    resetChallenge()
                  }}>
                    <option value="">{t('Not specified', '未指定')}</option>
                    <option value="commercial">
                      {t('Commercial mortgage', '商业住房贷款')}
                    </option>
                    <option value="provident_fund">
                      {t('Provident fund', '住房公积金贷款')}
                    </option>
                  </select>
                </label>
              </div>
              <div className={'audit-strip ' +
                (supported ? 'recorded' : 'unresolved')}>
                {supported
                  ? <CheckCircle size={24}/>
                  : <Info size={24}/>}
                <div>
                  <small>{t('SAVED AUDIT RESULT', '已保存审查结果')}</small>
                  <h3>{outcome}</h3>
                </div>
              </div>
            </section>

            <ReasoningCanvas
              date={date}
              loan={loan}
              outcome={outcome}
              supported={supported}
              zh={zh}
              sources={sourceIds.map(id => ({
                id,
                title: evidenceText(data.sources[id].title, zh),
                url: cleanUrl(data.sources[id].url),
                excluded: excluded.includes(id),
                quotes: result?.evidence
                  .filter(e => e.source_id === id)
                  .map(e => e.quote) ?? []
              }))}
            />

            <section className="panel">
              <div className="scientific-heading">
                <Layers size={24}/>
                <h2>{t('Knowledge microscope', '知识显微镜')}</h2>
              </div>
              <div className="tabs microscope-tabs">
                {[
                  ['document', 'Document', '文档'],
                  ['claim', 'Claim', '主张'],
                  ['condition', 'Condition', '条件'],
                  ['evidence', 'Evidence', '证据']
                ].map(([id, en, cn]) => (
                  <button key={id}
                    className={grain === id ? 'active' : ''}
                    onClick={() => setGrain(id)}>
                    {t(en, cn)}
                  </button>
                ))}
              </div>
              <div className="granular-content">
                {grain === 'document' &&
                  sourceIds.map(id => (
                    <p key={id}>
                      <a className="source-link"
                        href={cleanUrl(data.sources[id].url)}
                        target="_blank" rel="noreferrer">
                        {evidenceText(data.sources[id].title, zh)}
                        <ArrowUpRight size={15}/>
                      </a>
                    </p>
                  ))}
                {grain === 'claim' && <p>{outcome}</p>}
                {grain === 'condition' &&
                  <p>{date} · {loan === 'commercial'
                    ? t('Commercial mortgage', '商业住房贷款')
                    : loan === 'provident_fund'
                    ? t('Provident fund', '住房公积金贷款')
                    : t('Unspecified', '未指定')}
                    {' · '}
                    {t('Homes: 0 / Commercial loans: 1 / Fund loans: 0',
                       '住房：0 / 商业贷款：1 / 公积金贷款：0')}
                  </p>}
                {grain === 'evidence' &&
                  result?.evidence.map((e, i) => (
                    <EvidenceQuote key={i} quote={e.quote} zh={zh}/>
                  ))}
                {!result && grain !== 'claim' &&
                  <p>{t('No saved result', '暂无保存结果')}</p>}
              </div>
            </section>

            <section className="panel challenge-panel">
              <div className="eyebrow">
                {t('CHALLENGE THE CONCLUSION', '挑战结论')}
              </div>
              <h2>{t('What if evidence disappears?', '如果证据消失呢？')}</h2>
              <p>{t(
                'Exclude a recorded source to test the conclusion’s dependencies.',
                '排除已记录的来源，测试结论的证据依赖。'
              )}</p>

              {sourceIds.map(id => (
                <label key={id} className="challenge-row">
                  <span>{evidenceText(data.sources[id].title, zh)}</span>
                  <input type="checkbox"
                    checked={excluded.includes(id)}
                    onChange={() => toggleSource(id)}/>
                  <small>{t('Exclude', '排除')}</small>
                </label>
              ))}

              <button className="reset"
                onClick={resetChallenge}>
                <RotateCcw size={16}/>
                {t('Restore sources', '恢复来源')}
              </button>

              <h3 aria-live="polite">{outcome}</h3>
              <small>{t(
                'Local dependency simulation — not live ATGR reassessment.',
                '本地依赖模拟，非实时 ATGR 重新审查。'
              )}</small>
            </section>

            <section className="panel v9-engine-bridge">
              <div className="eyebrow">
                {t('LIVE VERIFICATION', '实时验证')}
              </div>
              <h2>{t(
                'Explore Evidence Lab',
                '探索证据实验室'
              )}</h2>
              <p>{t(
                'Open a live investigation to inspect model verification routes, unresolved evidence requirements and acceptance decisions.',
                '打开实时调查，检查模型验证路径、未解决的证据要求和结论接受决策。'
              )}</p>
              <button
                className="primary-action"
                onClick={() => navigate('studio')}
              >
                {t(
                  'Open Investigation Studio',
                  '进入知识调查工作室'
                )}
                <ArrowRight size={18}/>
              </button>
            </section>

            <div className="bottom-actions">
              <button onClick={() => navigate('compare')}>
                <ArrowLeft size={16}/>
                {t('Back to comparison', '返回对比')}
              </button>
            </div>
          </div>
        )}

        <footer className="product-footer">
          <strong>改观. / WHAT CHANGED?</strong>
          <span>{t('BUILT BY ZENITH · 2026', 'ZENITH 团队开发 · 2026')}</span>
        </footer>
      </main>
    </div>
  )
}
