import VerificationGate from './components/VerificationGate'
import ReasoningCanvas from './components/ReasoningCanvas'
import GranularMicroscope from './components/GranularMicroscope'
import BackendStatus from './components/BackendStatus'
import { useState } from 'react'
import {
  ArrowUpRight, GitBranch, CalendarDays,
  ShieldCheck, Layers, FlaskConical,
  BookOpen, Globe, RotateCcw, AlertCircle
} from 'lucide-react'
import evidenceRaw from './data/beijing_evidence.json?raw'
import demoRaw from './data/beijing_demo.json?raw'
import './App.css'

type Source = {
  title: string
  url: string
}

type Evidence = {
  source_id: string
  quote: string
}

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
  const [zh, setZh] = useState(false)
  const [date, setDate] = useState('2023-09-15')
  const [loan, setLoan] = useState('provident_fund')
  const [excluded, setExcluded] = useState<string[]>([])
  const [selected, setSelected] = useState<string | null>(null)
  const [granularity, setGranularity] = useState('claim')

  const t = (en: string, cn: string) => zh ? cn : en

  const result = data.results.find(
    r => r.application_date === date && r.loan_type === loan
  )

  const sourceIds = [...new Set(
    result?.evidence.map(e => e.source_id) ?? []
  )]

  const missing = sourceIds.filter(id => excluded.includes(id))
  const supported = Boolean(result) && missing.length === 0
  const first = result?.classification === 'first-home treatment'

  const outcome = !loan
    ? t('Clarification required', '需要进一步确认')
    : !supported
    ? t('Insufficient evidence', '证据不足')
    : first
    ? t('First-home treatment', '首套住房认定')
    : t('Second-home treatment', '二套住房认定')

  function toggleSource(id: string) {
    setExcluded(prev =>
      prev.includes(id)
        ? prev.filter(item => item !== id)
        : [...prev, id]
    )
  }

  function resetChallenge() {
    setExcluded([])
    setSelected(null)
  }

  return (
    <div className="shell">
      <aside className="sidebar">
        <div className="brand">改观<span>.</span></div>
        <div className="brand-sub">WHAT CHANGED?</div>

        <p className="nav-label">WORKSPACE</p>

        <nav>
          <a href="#overview"><BookOpen size={18}/>
            {t('Knowledge explorer', '知识探索')}
          </a>
          <a href="#timeline"><CalendarDays size={18}/>
            {t('Temporal intelligence', '时序智能')}
          </a>
          <a href="#granularity"><Layers size={18}/>
            {t('Granular analysis', '粒计算分析')}
          </a>
          <a href="#graph"><GitBranch size={18}/>
            {t('Evidence graph', '证据图谱')}
          </a>
          <a href="#challenge"><FlaskConical size={18}/>
            {t('Challenge laboratory', '验证实验室')}
          </a>
        </nav>

        <div className="sidebar-footer">
          <span className="dot"/>
          ZENITH · PROTOTYPE
        </div>
      </aside>

      <main>
        <header className="topbar">
          <BackendStatus zh={zh}/>
          <span>ZENITH / KNOWLEDGE INTELLIGENCE</span>
          <button onClick={() => setZh(!zh)}>
            <Globe size={16}/> {zh ? 'English' : '中文'}
          </button>
        </header>

        <section className="hero" id="overview">
          <div className="eyebrow">BEYOND STATIC KNOWLEDGE</div>
          <h1>{t('Knowledge changes.', '知识不断变化。')}</h1>
          <h1 className="accent">
            {t('Trace what changed.', '追溯变化的原因。')}
          </h1>
          <p>{t(
            'Explore how evidence, time and context transform the applicability of knowledge.',
            '探索证据、时间与条件如何改变知识的适用性。'
          )}</p>

          <div className="case-tag">
            HISTORICAL CASE / BEIJING / 2023
          </div>
        </section>

        <div className="notice">
          <AlertCircle size={18}/>
          {t(
            'Historical demonstration · Illustrative household · Saved audit data, not a live AI assessment.',
            '历史案例演示 · 示例家庭 · 已保存的审查数据，非实时 AI 评估。'
          )}
        </div>

        <section className="panel">
          <div className="eyebrow">01 / CONTEXT</div>
          <h2>{t('Explore the circumstances', '探索适用条件')}</h2>

          <div className="metrics">
            <div><span>{t('Homes in Beijing', '北京住房')}</span>
              <strong>0</strong>
            </div>
            <div><span>{t('Prior commercial mortgages', '商业贷款记录')}</span>
              <strong>1</strong>
            </div>
            <div><span>{t('Prior provident fund loans', '公积金贷款记录')}</span>
              <strong>0</strong>
            </div>
          </div>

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
              {t('Loan type', '贷款类型')}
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

          <a className="source-link"
             href={cleanUrl(demo[0].original_answer)}
             target="_blank" rel="noreferrer">
            {t('Open original Zhihu answer', '查看知乎原回答')}
            <ArrowUpRight size={16}/>
          </a>
        </section>

        <section className="panel" id="timeline">
          <div className="eyebrow">02 / TEMPORAL INTELLIGENCE</div>
          <h2>{t('Knowledge evolution', '知识演化')}</h2>

          <div className="timeline">
            <div><i/><strong>2021</strong>
              <p>{t('Original Zhihu answer', '知乎原回答')}</p>
            </div>
            <div><i/><strong>01 SEP 2023</strong>
              <p>{t('Commercial policy update', '商业贷款政策更新')}</p>
            </div>
            <div><i/><strong>01 NOV 2023</strong>
              <p>{t('Provident fund update', '公积金政策更新')}</p>
            </div>
          </div>
        </section>

        <section className={'panel verdict ' +
          (supported ? 'supported' : 'uncertain')}>
          <div className="eyebrow">03 / AUDIT RESULT</div>
          <ShieldCheck size={28}/>
          <h2>{outcome}</h2>
          <p>
            {!loan
              ? t('Specify the loan category before proceeding.',
                  '请先明确贷款类型。')
              : !result
              ? t('This combination is outside the saved dataset.',
                  '当前条件不在已保存的数据范围内。')
              : missing.length
              ? t('Required evidence has been excluded. The saved conclusion cannot be retained.',
                  '必要证据已被排除，无法保留原审查结论。')
              : t('This outcome is recorded in the historical evidence dataset.',
                  '该结果来自历史证据数据集。')}
          </p>
          <small> {date} · SAVED HISTORICAL AUDIT</small>
        </section>

        <section className="panel" id="granularity">
          <div className="eyebrow">04 / MULTI-GRANULARITY</div>
          <h2>{t('Inspect the knowledge', '多粒度知识分析')}</h2>

          <div className="tabs">
            {['document', 'claim', 'condition', 'evidence'].map(level =>
              <button key={level}
                className={granularity === level ? 'active' : ''}
                onClick={() => setGranularity(level)}>
                {level}
              </button>
            )}
          </div>

          <div className="granular-content">
            {granularity === 'document' &&
              <p>{t('Original Zhihu answer and subsequent policy documents.',
                   '知乎原回答及后续政策文件。')}</p>}
            {granularity === 'claim' &&
              <p>{outcome}</p>}
            {granularity === 'condition' &&
              <p>{date} · {loan || 'Unspecified'} ·
                Beijing homes: 0 · Commercial loans: 1 ·
                Provident fund loans: 0</p>}
            {granularity === 'evidence' &&
              <p>{result?.evidence.length ?? 0}
                {' '}{t('recorded evidence passages', '条证据片段')}</p>}
          </div>
        </section>

        <VerificationGate zh={zh}/>

        <GranularMicroscope zh={zh}/>

        <ReasoningCanvas
          date={date}
          loan={loan}
          outcome={outcome}
          supported={supported}
          zh={zh}
          sources={sourceIds.map(id => ({
            id,
            title: data.sources[id].title,
            url: cleanUrl(data.sources[id].url),
            excluded: excluded.includes(id),
            quotes: result?.evidence
              .filter(e => e.source_id === id)
              .map(e => e.quote) ?? []
          }))}
        />

        <section className="panel" id="graph">
          <div className="eyebrow">05 / EVIDENCE DEPENDENCIES</div>
          <h2>{t('Trace the conclusion', '追溯推理依据')}</h2>

          <div className="graph">
            <div className="graph-node context-node">
              {t('Date + loan type + household', '日期 + 贷款类型 + 家庭条件')}
            </div>
            <div className="connector"/>

            <div className="graph-sources">
              {sourceIds.map(id =>
                <button key={id}
                  className={'graph-node source-node ' +
                    (excluded.includes(id) ? 'removed' : '')}
                  onClick={() => setSelected(id)}>
                  {data.sources[id].title}
                  <small>{excluded.includes(id)
                    ? 'EXCLUDED' : 'VIEW EVIDENCE'}</small>
                </button>
              )}
              {!sourceIds.length && <p>No recorded evidence</p>}
            </div>

            <div className="connector"/>
            <div className={'graph-node outcome-node ' +
              (!supported ? 'removed' : '')}>
              {outcome}
            </div>
          </div>

          {selected && sourceIds.includes(selected) &&
            <div className="evidence-detail">
              <h3>{data.sources[selected].title}</h3>
              {result?.evidence
                .filter(e => e.source_id === selected)
                .map((e, i) =>
                  <blockquote key={i}>{e.quote}</blockquote>
                )}
              <a className="source-link"
                 href={cleanUrl(data.sources[selected].url)}
                 target="_blank" rel="noreferrer">
                {t('Inspect source', '查看来源')} <ArrowUpRight size={16}/>
              </a>
            </div>
          }
        </section>

        <section className="panel" id="challenge">
          <div className="eyebrow">06 / CHALLENGE LAB</div>
          <h2>{t('Challenge the evidence', '挑战证据')}</h2>
          <p>{t(
            'Remove a required source to test the saved conclusion’s dependencies.',
            '移除必要证据，测试已保存结论的依赖关系。'
          )}</p>

          {sourceIds.map(id =>
            <label className="challenge-row" key={id}>
              <span>{data.sources[id].title}</span>
              <input type="checkbox"
                checked={excluded.includes(id)}
                onChange={() => toggleSource(id)}/>
              <small>{t('Exclude', '排除')}</small>
            </label>
          )}

          <button className="reset" onClick={resetChallenge}>
            <RotateCcw size={16}/>
            {t('Restore evidence', '恢复证据')}
          </button>
          <h3>{outcome}</h3>
          <small>{t(
            'Local dependency simulation. Live ATGR reassessment is not connected yet.',
            '本地依赖模拟。尚未连接实时 ATGR 重新审查。'
          )}</small>
        </section>

        <footer>ZENITH — 改观 · WHAT CHANGED? — 2026</footer>
      </main>
    </div>
  )
}
