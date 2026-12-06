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
  transitions, before, after
}: {
  transitions: Obj[]
  before: string
  after: string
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
    return <p>No measured outcome transitions available.</p>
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
        aria-label="Measured outcome transition diagram"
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
                  {n.name} · {n.count}
                </text>
              )}
            </g>
          ))
        )}
      </svg>

      <p className="studio-muted">
        Ribbon width represents modeled context count.
        Hover over a transition to inspect its count.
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

  const drift = typeof metrics.decision_drift === 'number'
    ? `${show(metrics.decision_drift * 100)}%`
    : 'Not reported'

  return (
    <section className="dna-explorer">
      <div className="studio-kicker">
        KNOWLEDGE DNA / TEMPORAL EVOLUTION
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
        {' '}{show(metrics.status)}
      </div>

      {measured ? (
        <>
          <div className="dna-metrics">
            {([
              ['Decision drift', drift],
              ['Entropy change', metrics.entropy_change],
              ['Partition variation', metrics.partition_variation],
              ['Mutual information', metrics.mutual_information],
              ['Changed contexts', metrics.changed_context_count],
              ['Unchanged contexts', metrics.unchanged_context_count]
            ] as [string, unknown][]).map(([label, value]) => (
              <article key={label}>
                <small>{label}</small>
                <strong>{show(value)}</strong>
              </article>
            ))}
          </div>

          <h4>Decision partition evolution</h4>

          <FlowDiagram
            transitions={arr(
              metrics.outcome_transitions
            ).map(obj)}
            before={show(dna.before_version)}
            after={show(dna.after_version)}
          />

          <div className="dna-comparison">
            <article>
              <small>{show(dna.before_version)}</small>
              <strong>H = {show(earlier.decision_entropy)} bits</strong>
              <span>{show(earlier.partition_count)} partitions</span>
              <span>{show(earlier.context_count)} contexts</span>
            </article>

            <span className="dna-arrow">→</span>

            <article>
              <small>{show(dna.after_version)}</small>
              <strong>H = {show(later.decision_entropy)} bits</strong>
              <span>{show(later.partition_count)} partitions</span>
              <span>{show(later.context_count)} contexts</span>
            </article>
          </div>

          <h4>Attribute relevance evolution</h4>

          <div className="vmb-table-scroll">
            <table className="vmb-table">
              <thead>
                <tr>
                  <th>Attribute</th>
                  <th>Earlier IG</th>
                  <th>Later IG</th>
                  <th>Change</th>
                  <th>Transition</th>
                </tr>
              </thead>
              <tbody>
                {Object.entries(
                  obj(metrics.attribute_changes)
                ).map(([name, data]) => {
                  const a = obj(data)

                  return (
                    <tr key={name}>
                      <td>{name}</td>
                      <td>{show(a.before_information_gain)}</td>
                      <td>{show(a.after_information_gain)}</td>
                      <td>{show(a.delta_information_gain)}</td>
                      <td>{show(a.marginal_relevance_transition)}</td>
                    </tr>
                  )
                })}
              </tbody>
            </table>
          </div>

          <h4>Changed contextual knowledge</h4>

          {arr(metrics.changed_contexts).length === 0 && (
            <p className="studio-muted">
              No changed contexts reported.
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
                    {show(row.before)}
                  </span>

                  <span>→</span>

                  <span style={{
                    borderColor: color(String(row.after))
                  }}>
                    {show(row.after)}
                  </span>
                </div>
              </article>
            )
          })}
        </>
      ) : (
        <p className="studio-muted">
          Measured DNA values are not established
          for this comparison.
        </p>
      )}

      <h4>Temporal rough-set analysis</h4>

      <div className="dna-comparison">
        {[old, next].map((r, i) => (
          <article key={i}>
            <small>{i === 0 ? 'Earlier' : 'Later'}</small>
            <strong>Core: {show(r.core)}</strong>
            <span>Reducts: {show(r.reducts)}</span>
            <span>
              Dependency degree: {show(r.dependency_degree)}
            </span>
            <span>
              Positive region: {show(r.positive_region_size)}
            </span>
          </article>
        ))}
      </div>

      <div className="dna-metrics">
        <article>
          <small>Model-removed questions</small>
          <strong>{show(comparison.model_removed_questions)}</strong>
        </article>

        <article>
          <small>Model-emerged questions</small>
          <strong>{show(comparison.model_emerged_questions)}</strong>
        </article>
      </div>

      <div className="vmb-verification-boundary">
        <h4>Scientific interpretation boundary</h4>

        {([
          ['Weighting', dna.weighting],
          ['Evidence evolution', dna.evidence_evolution],
          ['Factual verification', dna.factual_verification],
          ['Operational question elimination',
            comparison.operational_question_elimination],
          ['Acceptance authorized',
            comparison.acceptance_authorized]
        ] as [string, unknown][]).map(([label, value]) => (
          <div className="library-status" key={label}>
            <span>{label}</span>
            <strong>{show(value)}</strong>
          </div>
        ))}

        <p className="studio-muted">
          {show(dna.scope_note)}
        </p>
      </div>
    </section>
  )
}
