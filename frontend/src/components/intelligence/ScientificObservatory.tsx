import { useMemo, useState, useId } from 'react'
import { motion, useReducedMotion } from 'framer-motion'
import {
  Activity, Atom, Layers3, ShieldCheck,
  Database, Search, ArrowDownUp
} from 'lucide-react'
import {
  ResponsiveContainer,
  AreaChart, Area,
  BarChart, Bar,
  PieChart, Pie, Cell,
  RadialBarChart, RadialBar,
  CartesianGrid, XAxis, YAxis, Tooltip
} from 'recharts'
import './scientific-observatory.css'

type Obj = Record<string, unknown>

function obj(value: unknown): Obj {
  return value && typeof value === 'object' &&
    !Array.isArray(value) ? value as Obj : {}
}

function num(value: unknown): number | null {
  return typeof value === 'number' &&
    Number.isFinite(value) ? value : null
}

const colors: Record<string, string> = {
  SUPPORTED: '#38e6b7',
  UNSUPPORTED: '#ff769c',
  UNKNOWN: '#a0a8c8',
  CONFLICT: '#ffc078'
}

interface Props {
  analysis: Obj | null
  comparison: Obj | null
  latestExecution: Obj | null
  zh: boolean
}

export default function ScientificObservatory({
  analysis, comparison, latestExecution, zh
}: Props) {
  const t = (en: string, cn: string) => zh ? cn : en
  const reduced = useReducedMotion()
  const uid = useId()
  const [search, setSearch] = useState('')
  const [ascending, setAscending] = useState(true)

  const blocked =
    latestExecution?.reasoning_executed === false ||
    latestExecution?.status === 'EVIDENCE_EXECUTION_BLOCKED'

  const inspection = obj(obj(analysis?.refinement).inspection)
  const entropy = blocked ? null : num(inspection.entropy)

  const contexts = useMemo(() => {
    if (blocked || !Array.isArray(analysis?.compatible_contexts)) {
      return []
    }
    return analysis.compatible_contexts.map(obj)
  }, [analysis, blocked])

  const gate = obj(latestExecution?.evidence_execution_gate)
  const coverage = num(gate.snapshot_coverage)

  const outcomes = useMemo(() => {
    const counts: Record<string, number> = {}

    for (const context of contexts) {
      const name = String(context.outcome ?? 'UNKNOWN')
      counts[name] = (counts[name] ?? 0) + 1
    }

    return Object.entries(counts).map(([name, value]) => ({
      name,
      value,
      color: colors[name] ?? '#dfff77'
    }))
  }, [contexts])

  const gains = blocked ? [] : Object.entries(
    obj(obj(analysis?.refinement).information_gain)
  ).flatMap(([name, value]) =>
    num(value) === null ? [] : [{ name, value: num(value) }]
  )

  const timeline = blocked ? [] : [
    obj(comparison?.before),
    obj(comparison?.after)
  ].flatMap(record => {
    const entropy = num(
      obj(obj(record.refinement).inspection).entropy
    )

    if (entropy === null) return []

    return [{
      name: String(record.version ?? ''),
      entropy
    }]
  })

  const rows = contexts
    .filter(row => JSON.stringify(row).toLowerCase()
      .includes(search.toLowerCase()))
    .sort((a, b) => {
      const order = String(a.outcome).localeCompare(
        String(b.outcome)
      )
      return ascending ? order : -order
    })

  const kpis = [
    {
      label: t('Decision entropy', '决策熵'),
      value: entropy === null ? '—' : entropy.toFixed(3),
      unit: t('bits', '比特'),
      icon: Activity
    },
    {
      label: t('Compatible contexts', '兼容上下文'),
      value: !blocked && Array.isArray(
        analysis?.compatible_contexts
      ) ? contexts.length : '—',
      unit: t('modeled contexts', '模型上下文'),
      icon: Layers3
    },
    {
      label: t('Evidence coverage', '证据覆盖率'),
      value: coverage === null ? '—' :
        `${(coverage * 100).toFixed(0)}%`,
      unit: t('at execution', '执行时'),
      icon: Database
    },
    {
      label: t('Execution gate', '执行门控'),
      value: String(gate.status ?? '—'),
      unit: t('not factual certification', '非事实认证'),
      icon: ShieldCheck
    }
  ]

  const tooltip = {
    background: '#171719',
    border: '1px solid #414146',
    borderRadius: 12,
    color: '#f5f3ff'
  }

  function empty() {
    return (
      <div className="obs-empty">
        <Activity size={25}/>
        <span>{blocked
          ? t('Execution blocked', '执行已阻止')
          : t('No measurement reported', '暂无测量结果')
        }</span>
      </div>
    )
  }

  return (
    <section className="observatory">
      <motion.header
        className="obs-header"
        initial={reduced ? false : {opacity: 0, y: 16}}
        animate={{opacity: 1, y: 0}}
      >
        <div>
          <span className="obs-eyebrow">
            <Atom size={16}/>
            ZENITH / KNOWLEDGE INTELLIGENCE
          </span>

          <h2>
            {t('Scientific', '科学')}{' '}
            <span>{t('Observatory', '观测站')}</span>
          </h2>

          <p>{t(
            'Explore the structure, uncertainty and evolution of knowledge.',
            '探索知识的结构、不确定性与演化。'
          )}</p>
        </div>

        <div className="obs-orbit" aria-hidden="true">
          <i/><i/><i/>
          <div><Atom size={42}/></div>
        </div>
      </motion.header>

      {blocked && (
        <div className="obs-blocked" role="alert">
          {t(
            'Evidence integrity gate blocked reasoning. No decision measurements are released.',
            '证据完整性门控已阻止推理，不发布决策测量结果。'
          )}
        </div>
      )}

      <div className="obs-kpis">
        {kpis.map(({label,value,unit,icon: Icon}, i) => (
          <motion.article
            className="obs-card obs-kpi"
            key={label}
            initial={reduced ? false : {opacity:0,y:15}}
            animate={{opacity:1,y:0}}
            transition={{delay: reduced ? 0 : i * 0.08}}
          >
            <div className="obs-kpi-icon">
              <Icon size={19}/>
            </div>
            <small>{label}</small>
            <strong>{value}</strong>
            <span>{unit}</span>
          </motion.article>
        ))}
      </div>

      <div className="obs-chart-grid">

        <article className="obs-card">
          <h3>{t('Decision composition', '决策组成')}</h3>
          <p>{t('Compatible modeled contexts', '兼容模型上下文')}</p>
          {outcomes.length ? (
            <>
              <div className="obs-chart">
                <ResponsiveContainer width="100%" height="100%">
                  <PieChart>
                    <Pie
                      data={outcomes}
                      dataKey="value"
                      nameKey="name"
                      innerRadius="58%"
                      outerRadius="85%"
                      paddingAngle={3}
                      stroke="none"
                      isAnimationActive={!reduced}
                    >
                      {outcomes.map(row => (
                        <Cell key={row.name} fill={row.color}/>
                      ))}
                    </Pie>
                    <Tooltip contentStyle={tooltip}/>
                  </PieChart>
                </ResponsiveContainer>

                <div className="obs-ring-center">
                  <strong>{contexts.length}</strong>
                  <small>{t('contexts','上下文')}</small>
                </div>
              </div>

              <div className="obs-legend">
                {outcomes.map(row => (
                  <span key={row.name}>
                    <i style={{background: row.color}}/>
                    {row.name}: {row.value}
                  </span>
                ))}
              </div>
            </>
          ) : empty()}
        </article>

        <article className="obs-card">
          <h3>{t('Information gain','信息增益')}</h3>
          <p>{t('Contextual attribute relevance','上下文属性相关性')}</p>

          {gains.length ? (
            <div className="obs-chart">
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={gains}>
                  <defs>
                    <linearGradient id={`${uid}-bar`} x1="0" y1="0" x2="0" y2="1">
                      <stop offset="0%" stopColor="#e9ffa6"/>
                      <stop offset="100%" stopColor="#829e37"/>
                    </linearGradient>
                  </defs>
                  <CartesianGrid
                    stroke="#343438"
                    strokeDasharray="3 5"
                    vertical={false}
                  />
                  <XAxis dataKey="name" stroke="#b9b9c0"/>
                  <YAxis stroke="#b9b9c0"/>
                  <Tooltip contentStyle={tooltip}/>
                  <Bar
                    dataKey="value"
                    fill={`url(#${uid}-bar)`}
                    radius={[8,8,0,0]}
                    isAnimationActive={!reduced}
                  />
                </BarChart>
              </ResponsiveContainer>
            </div>
          ) : empty()}
        </article>

        <article className="obs-card">
          <h3>{t('Entropy evolution','熵演化')}</h3>
          <p>{t('Recorded version comparison','已记录的版本比较')}</p>

          {timeline.length === 2 ? (
            <div className="obs-chart">
              <ResponsiveContainer width="100%" height="100%">
                <AreaChart data={timeline}>
                  <defs>
                    <linearGradient id={`${uid}-area`} x1="0" y1="0" x2="0" y2="1">
                      <stop offset="0%" stopColor="#38e8f4" stopOpacity={0.5}/>
                      <stop offset="100%" stopColor="#38e8f4" stopOpacity={0}/>
                    </linearGradient>
                  </defs>
                  <CartesianGrid
                    stroke="#343438"
                    strokeDasharray="3 5"
                    vertical={false}
                  />
                  <XAxis dataKey="name" stroke="#b9b9c0"/>
                  <YAxis stroke="#b9b9c0"/>
                  <Tooltip contentStyle={tooltip}/>
                  <Area
                    type="linear"
                    dataKey="entropy"
                    stroke="#45e4f0"
                    strokeWidth={3}
                    fill={`url(#${uid}-area)`}
                    dot={{r:5}}
                    isAnimationActive={!reduced}
                  />
                </AreaChart>
              </ResponsiveContainer>
            </div>
          ) : empty()}
        </article>

        <article className="obs-card">
          <h3>{t('Evidence coverage','证据覆盖率')}</h3>
          <p>{t('Latest execution snapshot','最近一次执行快照')}</p>

          {coverage !== null ? (
            <div className="obs-chart">
              <ResponsiveContainer width="100%" height="100%">
                <RadialBarChart
                  innerRadius="65%"
                  outerRadius="95%"
                  startAngle={180}
                  endAngle={0}
                  data={[{
                    name: t('Coverage','覆盖率'),
                    value: coverage * 100,
                    fill: blocked ? '#ffc078' : '#38e6b7'
                  }]}
                >
                  <PolarCoverageAxis/>
                  <RadialBar
                    dataKey="value"
                    background={{fill:'#303033'}}
                    cornerRadius={10}
                    isAnimationActive={!reduced}
                  />
                  <Tooltip contentStyle={tooltip}/>
                </RadialBarChart>
              </ResponsiveContainer>
              <div className="obs-ring-center obs-gauge">
                <strong>{(coverage * 100).toFixed(0)}%</strong>
                <small>{String(gate.status ?? '')}</small>
              </div>
            </div>
          ) : empty()}
        </article>
      </div>

      <article className="obs-card obs-table-card">
        <div className="obs-table-head">
          <div>
            <h3>{t('Context explorer','上下文探索器')}</h3>
            <p>{t('Inspect actual modeled contexts','检查实际模型上下文')}</p>
          </div>

          <label className="obs-search">
            <Search size={17}/>
            <input
              aria-label={t('Search contexts','搜索上下文')}
              placeholder={t('Search contexts…','搜索上下文…')}
              value={search}
              onChange={e=>setSearch(e.target.value)}
            />
          </label>
        </div>

        <div className="obs-table-scroll">
          <table>
            <thead>
              <tr>
                <th>{t('Context','上下文')}</th>
                <th>
                  <button onClick={()=>setAscending(v=>!v)}>
                    {t('Outcome','结果')}
                    <ArrowDownUp size={14}/>
                  </button>
                </th>
              </tr>
            </thead>
            <tbody>
              {rows.map((row,i)=>(
                <tr key={i}>
                  <td>{Object.entries(row)
                    .filter(([key])=>key!=='outcome')
                    .map(([key,value])=>`${key}: ${String(value)}`)
                    .join(' · ')}</td>
                  <td>
                    <span style={{
                      color: colors[String(row.outcome)] ?? '#dfff77'
                    }}>
                      {String(row.outcome ?? 'UNKNOWN')}
                    </span>
                  </td>
                </tr>
              ))}
              {!rows.length && (
                <tr>
                  <td colSpan={2}>
                    {t('No matching context records','无匹配上下文记录')}
                  </td>
                </tr>
              )}
            </tbody>
          </table>
        </div>
      </article>

      <footer className="obs-footer">
        <ShieldCheck size={16}/>
        {t(
          'Live backend measurements. Evidence integrity is not independent factual verification.',
          '真实后端测量结果。证据完整性不等于独立事实验证。'
        )}
      </footer>
    </section>
  )
}

import { PolarAngleAxis } from 'recharts'

function PolarCoverageAxis() {
  return <PolarAngleAxis type="number" domain={[0,100]} tick={false}/>
}
