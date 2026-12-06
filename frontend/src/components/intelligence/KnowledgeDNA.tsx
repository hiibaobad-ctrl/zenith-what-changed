import { knowledgeStatus } from '../../utils/knowledgeI18n'
import { useState } from 'react'

type Obj = Record<string, unknown>

function obj(value: unknown): Obj {
  return value && typeof value === 'object'
    && !Array.isArray(value) ? value as Obj : {}
}

function arr(value: unknown): unknown[] {
  return Array.isArray(value) ? value : []
}

function show(value: unknown): string {
  if (value == null) return 'Not reported'
  if (typeof value === 'number') {
    return Number(value.toFixed(4)).toString()
  }
  return typeof value === 'object'
    ? JSON.stringify(value) : String(value)
}

function color(outcome: string) {
  return ({
    SUPPORTED: '#39887b',
    UNSUPPORTED: '#bd865c',
    UNKNOWN: '#929ba5',
    CONFLICT: '#b94c5c'
  } as Record<string, string>)[outcome] ?? '#84928e'
}

function FlowDiagram({
  transitions, before, after, zh
}: {
  transitions: Obj[]
  before: string
  after: string
  zh: boolean
}) {
  const valid = transitions.filter(row =>
    typeof row.count === 'number' &&
    Number.isFinite(row.count) &&
    row.count > 0 &&
    typeof row.before === 'string' &&
    typeof row.after === 'string'
  )

  const total = valid.reduce(
    (sum, row) => sum + Number(row.count), 0
  )

  if (!total) {
    return <p>{zh ? '暂无已测量的结果演化数据。' : 'No measured outcome transitions available.'}</p>
  }

  const left = [...new Set(valid.map(
    row => String(row.before)
  ))]

  const right = [...new Set(valid.map(
    row => String(row.after)
  ))]

  const height = Math.max(
    260, Math.max(left.length, right.length) * 60 + 80
  )

  const gap = 14
  const scale = (
    height - 80 -
    gap * (Math.max(left.length, right.length) - 1)
  ) / total

  function layout(names: string[], side: string) {
    let y = 50

    return names.map(name => {
      const count = valid.filter(
        row => row[side] === name
      ).reduce(
        (sum, row) => sum + Number(row.count), 0
      )

      const h = count * scale
      const node = { name, count, y, h }
      y += h + gap

      return node
    })
  }

  const a = layout(left, 'before')
  const b = layout(right, 'after')

  const offsetsA = new Map(a.map(n => [n.name, n.y]))
  const offsetsB = new Map(b.map(n => [n.name, n.y]))

  const flows = valid.map(row => {
    const from = String(row.before)
    const to = String(row.after)
    const y1 = offsetsA.get(from) ?? 0
    const y2 = offsetsB.get(to) ?? 0
    const h = Number(row.count) * scale

    offsetsA.set(from, y1 + h)
    offsetsB.set(to, y2 + h)

    return { from, to, y1, y2, h, count: row.count }
  })

  return (
    <div className="dna-flow">
      <svg
        viewBox={`0 0 720 ${height}`}
        role="img"
        aria-label={zh ? '已测量的决策结果演化图' : 'Measured outcome transition diagram'}
      >
        <text x="110" y="26" textAnchor="middle">
          {before}
        </text>

        <text x="610" y="26" textAnchor="middle">
          {after}
        </text>

        {flows.map((f, i) => (
          <path
            key={i}
            d={`M 210 ${f.y1}
                C 340 ${f.y1} 380 ${f.y2} 510 ${f.y2}
                L 510 ${f.y2 + f.h}
                C 380 ${f.y2 + f.h}
                  340 ${f.y1 + f.h} 210 ${f.y1 + f.h}
                Z`}
            fill={color(f.to)}
            opacity={f.from === f.to ? 0.25 : 0.55}
            className="dna-ribbon"
          >
            <title>
              {f.from} to {f.to}: {show(f.count)} contexts
            </title>
          </path>
        ))}

        {[a, b].map((nodes, side) =>
          nodes.map(n => (
            <g key={`${side}-${n.name}`}>
              <rect
                x={side === 0 ? 10 : 510}
                y={n.y}
                width={200}
                height={n.h}
                fill={color(n.name)}
                rx={5}
              />

              <title>{n.name}: {n.count} contexts</title>

              {n.h >= 28 && (
                <text
                  x={side === 0 ? 110 : 610}
                  y={n.y + n.h / 2 + 5}
                  textAnchor="middle"
                  fill="white"
                  className="dna-node-label"
                >
                  {knowledgeStatus(n.name, zh)} · {n.count}
                </text>
              )}
            </g>
          ))
        )}
      </svg>

      <p className="studio-muted">
        {zh ? '连线宽度表示建模上下文数量。将鼠标悬停在连线上可查看具体数量。' : 'Ribbon width represents modeled context count. Hover over a transition to inspect its count.'}
      </p>
    </div>
  )
}

export default function KnowledgeDNA({
  comparison, zh
}: {
  comparison: Obj
  zh: boolean
}) {
  const t = (en: string, cn: string) => zh ? cn : en

  const [scope, setScope] =
    useState<'global' | 'contextual'>('global')

  const dna = obj(comparison.knowledge_dna)
  const metrics = obj(dna[scope])
  const earlier = obj(metrics.before)
  const later = obj(metrics.after)
  const reducts = obj(comparison.temporal_reducts)
  const old = obj(reducts.old)
  const next = obj(reducts.new)

  const measured = metrics.status === 'MEASURED'

  const measurementStatus =
    metrics.status ?? comparison.knowledge_dna_status

  const drift = typeof metrics.decision_drift === 'number'
    ? `${show(metrics.decision_drift * 100)}%`
    : 'Not reported'

  return (
    <section className="dna-explorer">
      <div className="studio-kicker">
        {t('KNOWLEDGE DNA / TEMPORAL EVOLUTION', '知识DNA / 时序演化')}
      </div>

      <h3>{t(
        'Knowledge DNA Explorer',
        '知识DNA探索器'
      )}</h3>

      <p className="studio-muted">
        {t(
          'Investigate how decision structures evolve across knowledge versions.',
          '探索决策结构如何随知识版本演化。'
        )}
      </p>

      <div className="vmb-inspector-tabs">
        <button
          type="button"
          className={scope === 'global'
            ? 'studio-primary' : 'studio-secondary'}
          onClick={() => setScope('global')}
        >
          {t('Global knowledge', '全局知识')}
        </button>

        <button
          type="button"
          className={scope === 'contextual'
            ? 'studio-primary' : 'studio-secondary'}
          onClick={() => setScope('contextual')}
        >
          {t('Selected context', '选定上下文')}
        </button>
      </div>

      <div className="studio-notice">
        {t('Measurement status', '测量状态')}:
        {' '}{measurementStatus === 'WITHHELD_INCOMPLETE_MODEL'
          ? t('Withheld — incomplete model', '已暂缓 — 模型不完整')
          : knowledgeStatus(measurementStatus, zh)}
      </div>

      {measured ? (
        <>
          <div className="dna-metrics">
            {([
              [t('Decision drift', '决策漂移'), drift],
              [t('Entropy change', '决策熵变化'), metrics.entropy_change],
              [t('Partition variation', '划分变异度'), metrics.partition_variation],
              [t('Mutual information', '互信息'), metrics.mutual_information],
              [t('Changed contexts', '变化的上下文'), metrics.changed_context_count],
              [t('Unchanged contexts', '未变化的上下文'), metrics.unchanged_context_count]
            ] as [string, unknown][]).map(([label, value]) => (
              <article key={label}>
                <small>{label}</small>
                <strong>{knowledgeStatus(value, zh)}</strong>
              </article>
            ))}
          </div>

          <h4>{t('Decision partition evolution', '决策划分演化')}</h4>

          <FlowDiagram
            zh={zh}
            transitions={arr(
              metrics.outcome_transitions
            ).map(obj)}
            before={knowledgeStatus(dna.before_version, zh)}
            after={knowledgeStatus(dna.after_version, zh)}
          />

          <div className="dna-comparison">
            <article>
              <small>{knowledgeStatus(dna.before_version, zh)}</small>
              <strong>H = {show(earlier.decision_entropy)} {t('bits', '比特')}</strong>
              <span>{show(earlier.partition_count)} {t('partitions', '个划分')}</span>
              <span>{show(earlier.context_count)} {t('contexts', '个上下文')}</span>
            </article>

            <span className="dna-arrow">→</span>

            <article>
              <small>{knowledgeStatus(dna.after_version, zh)}</small>
              <strong>H = {show(later.decision_entropy)} {t('bits', '比特')}</strong>
              <span>{show(later.partition_count)} {t('partitions', '个划分')}</span>
              <span>{show(later.context_count)} {t('contexts', '个上下文')}</span>
            </article>
          </div>

          <h4>{t('Attribute relevance evolution', '属性相关性演化')}</h4>

          <div className="vmb-table-scroll">
            <table className="vmb-table">
              <thead>
                <tr>
                  <th>{t('Attribute', '属性')}</th>
                  <th>{t('Earlier IG', '早期信息增益')}</th>
                  <th>{t('Later IG', '后期信息增益')}</th>
                  <th>{t('Change', '变化量')}</th>
                  <th>{t('Transition', '演化状态')}</th>
                </tr>
              </thead>
              <tbody>
                {Object.entries(
                  obj(metrics.attribute_changes)
                ).map(([name, data]) => {
                  const a = obj(data)

                  return (
                    <tr key={name}>
                      <td>{knowledgeStatus(name, zh)}</td>
                      <td>{show(a.before_information_gain)}</td>
                      <td>{show(a.after_information_gain)}</td>
                      <td>{show(a.delta_information_gain)}</td>
                      <td>{knowledgeStatus(a.marginal_relevance_transition, zh)}</td>
                    </tr>
                  )
                })}
              </tbody>
            </table>
          </div>

          <h4>{t('Changed contextual knowledge', '发生变化的上下文知识')}</h4>

          {arr(metrics.changed_contexts).length === 0 && (
            <p className="studio-muted">
              {t('No changed contexts reported.', '未报告发生变化的上下文。')}
            </p>
          )}

          {arr(metrics.changed_contexts).map((value, i) => {
            const row = obj(value)

            return (
              <article className="dna-change" key={i}>
                <strong>
                  {Object.entries(obj(row.context)).map(
                    ([k, v]) => `${k}: ${show(v)}`
                  ).join(' · ')}
                </strong>

                <div className="dna-transition">
                  <span style={{
                    borderColor: color(String(row.before))
                  }}>
                    {knowledgeStatus(row.before, zh)}
                  </span>

                  <span>→</span>

                  <span style={{
                    borderColor: color(String(row.after))
                  }}>
                    {knowledgeStatus(row.after, zh)}
                  </span>
                </div>
              </article>
            )
          })}
        </>
      ) : (
        <p className="studio-muted">
          {measurementStatus === 'WITHHELD_INCOMPLETE_MODEL'
            ? t(
                'Comparison executed successfully, but unresolved model outcomes prevent valid DNA measurements.',
                '比较已成功执行，但模型中尚未确定的结果使知识DNA测量暂不可用。'
              )
            : t(
                'Measured DNA values are not established for this comparison.',
                '本次比较尚未确立可测量的知识DNA结果。'
              )}
        </p>
      )}

      <h4>{t('Temporal rough-set analysis', '时序粗糙集分析')}</h4>

      <div className="dna-comparison">
        {[old, next].map((r, i) => (
          <article key={i}>
            <small>{i === 0 ? t('Earlier', '早期') : t('Later', '后期')}</small>
            <strong>{t('Core', '核')}: {show(r.core)}</strong>
            <span>{t('Reducts', '约简')}: {show(r.reducts)}</span>
            <span>
              {t('Dependency degree', '依赖度')}: {show(r.dependency_degree)}
            </span>
            <span>
              {t('Positive region', '正域')}: {show(r.positive_region_size)}
            </span>
          </article>
        ))}
      </div>

      <div className="dna-metrics">
        <article>
          <small>{t("Model-removed questions", "模型移除的问题")}</small>
          <strong>{show(comparison.model_removed_questions)}</strong>
        </article>

        <article>
          <small>{t("Model-emerged questions", "模型新增的问题")}</small>
          <strong>{show(comparison.model_emerged_questions)}</strong>
        </article>
      </div>

      <div className="vmb-verification-boundary">
        <h4>{t('Scientific interpretation boundary', '科学解释边界')}</h4>

        {([
          [t('Weighting', '加权方式'), dna.weighting],
          [t('Evidence evolution', '证据演化'), dna.evidence_evolution],
          [t('Factual verification', '事实验证'), dna.factual_verification],
          [t('Operational question elimination', '实际问题消除'),
            comparison.operational_question_elimination],
          [t('Acceptance authorized', '已授权接受结论'),
            comparison.acceptance_authorized]
        ] as [string, unknown][]).map(([label, value]) => (
          <div className="library-status" key={label}>
            <span>{label}</span>
            <strong>{knowledgeStatus(value, zh)}</strong>
          </div>
        ))}

        <p className="studio-muted">
          {zh ? '边际信息增益不等同于粗糙集核成员资格或实际问题消除。' : show(dna.scope_note)}
        </p>
      </div>
    </section>
  )
}
