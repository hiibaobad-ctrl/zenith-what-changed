import { lazy, Suspense } from 'react'
import { SceneBoundary } from '../immersive/ImmersiveHero'
import { useState, useMemo } from 'react'
import {
  buildKnowledgeGraph
} from '../../utils/knowledgeGraph'
import type {
  GraphKind
} from '../../utils/knowledgeGraph'

const GraphUniverse = lazy(
  () => import('../immersive/GraphUniverse')
)

type Obj = Record<string, unknown>

interface Props {
  model: Obj
  provenance: Obj
  analysis: Obj | null
  comparison: Obj | null
  registration: Obj | null
  retrieval: Obj | null
  zh: boolean
}

const COLORS: Record<GraphKind, string> = {
  claim: '#8ce0cc',
  source: '#83b8f0',
  assertion: '#b8a1ed',
  context: '#7ec4e8',
  decision: '#83d7b1',
  version: '#86b8ee',
  proposal: '#c5a0ed',
  review: '#ebbf7f',
  granule: '#6cd6ca',
  evolution: '#f0cc84',
  reduct: '#d7b3ef',
  verification: '#eda58d',
  registry: '#a4d9a7'
}

const LABELS: Record<GraphKind, [string, string]> = {
  claim: ['Claim', '知识主张'],
  source: ['Source', '证据来源'],
  assertion: ['Assertion', '证据断言'],
  context: ['Context', '上下文'],
  decision: ['Decision', '决策'],
  version: ['Version', '时间版本'],
  proposal: ['AI proposal', 'AI 草案'],
  review: ['Human review', '人工审查'],
  granule: ['Granulation', '粒化分析'],
  evolution: ['Evolution', '知识演化'],
  reduct: ['Rough sets', '粗糙集'],
  verification: ['Verification', '验证'],
  registry: ['Registry', '知识注册']
}

const LAYERS: GraphKind[][] = [
  ['source'],
  ['proposal', 'review', 'claim'],
  ['assertion', 'context'],
  ['version', 'decision'],
  ['granule', 'evolution', 'reduct'],
  ['verification', 'registry']
]

function shorten(text: string, limit = 22) {
  return text.length > limit
    ? text.slice(0, limit - 1) + '…'
    : text
}

export default function LivingKnowledgeGraph({
  model,
  provenance,
  analysis,
  comparison,
  registration,
  retrieval,
  zh
}: Props) {

  const t = (en: string, cn: string) => zh ? cn : en

  const [selected, setSelected] = useState('claim')
  const [filter, setFilter] = useState('all')
  const [query, setQuery] = useState('')
  const [zoom, setZoom] = useState(1)
  const [fit, setFit] = useState(true)
  const [focus, setFocus] = useState(false)
  const [threeD, setThreeD] = useState(true)

  const graph = useMemo(
    () => buildKnowledgeGraph(
      model,
      provenance,
      analysis,
      comparison,
      registration,
      retrieval
    ),
    [model, provenance, analysis, comparison, registration, retrieval]
  )

  const active = graph.nodes.find(n => n.id === selected)

  const neighbors = new Set<string>([selected])

  for (const edge of graph.edges) {
    if (edge.source === selected) {
      neighbors.add(edge.target)
    }

    if (edge.target === selected) {
      neighbors.add(edge.source)
    }
  }

  const visible = graph.nodes.filter(n => {
    const categoryMatch =
      filter === 'all' || n.kind === filter

    const searchMatch = !query.trim() ||
      (
        n.label + ' ' +
        n.kind + ' ' +
        JSON.stringify(n.data)
      ).toLowerCase().includes(query.toLowerCase())

    return categoryMatch &&
      searchMatch &&
      (!focus || neighbors.has(n.id))
  })

  const visibleIds = new Set(visible.map(n => n.id))

  const visibleEdges = graph.edges.filter(
    e => visibleIds.has(e.source) &&
      visibleIds.has(e.target)
  )

  const layerGroups = LAYERS.map((kinds, index) => ({
    index,
    nodes: visible.filter(n => kinds.includes(n.kind))
  }))

  const displayedLayers = focus
    ? layerGroups.filter(group => group.nodes.length > 0)
    : layerGroups

  const groups = displayedLayers.map(group => group.nodes)

  const width = focus
    ? Math.max(440, groups.length * 220)
    : 1320

  const height = Math.max(
    focus ? 340 : 570,
    Math.max(0, ...groups.map(g => g.length)) * 100 + 130
  )

  const positions = new Map<
    string,
    { x: number; y: number }
  >()

  groups.forEach((group, column) => {
    group.forEach((node, index) => {
      positions.set(node.id, {
        x: (column + 0.5) * width /
          Math.max(groups.length, 1),
        y: (index + 1) * height / (group.length + 1)
      })
    })
  })

  const relations = graph.edges.filter(
    e => e.source === selected || e.target === selected
  )

  const sourceText = active?.kind === 'source'
    ? active.data.original_text
    : null

  const quote = active?.kind === 'assertion'
    ? active.data.quote
    : null

  const headings = [
    t('Evidence', '证据'),
    t('Construction', '知识构建'),
    t('Knowledge units', '知识单元'),
    t('Decision space', '决策空间'),
    t('Reasoning', '科学推理'),
    t('Assurance', '验证与持久化')
  ]

  return (
    <section className="lkg-shell">

      <header className="lkg-header">
        <div>
          <div className="lkg-kicker">
            ZENITH / LIVING KNOWLEDGE
          </div>

          <h2>{t(
            'Living Knowledge Graph',
            '动态知识图谱'
          )}</h2>

          <p>{t(
            'Explore how evidence becomes knowledge and how knowledge evolves.',
            '探索证据如何形成知识，以及知识如何演化。'
          )}</p>
        </div>

        <div className="lkg-counts">
          <div>
            <strong>{graph.nodes.length}</strong>
            <small>{t('Nodes', '节点')}</small>
          </div>
          <div>
            <strong>{graph.edges.length}</strong>
            <small>{t('Relationships', '关系')}</small>
          </div>
          <div>
            <strong>{graph.diagnostics.length}</strong>
            <small>{t('Diagnostics', '诊断')}</small>
          </div>
        </div>
      </header>

      <div className="lkg-toolbar">

        <button
          type="button"
          aria-pressed={threeD}
          onClick={() => setThreeD(value => !value)}
        >
          {threeD
            ? t('Switch to 2D', '切换二维')
            : t('Explore in 3D', '三维探索')}
        </button>


        <input
          aria-label={t('Search graph', '搜索图谱')}
          placeholder={t(
            'Search claims, evidence, contexts…',
            '搜索知识、证据、上下文……'
          )}
          value={query}
          onChange={e => setQuery(e.target.value)}
        />

        <select
          aria-label={t('Node category', '节点类别')}
          value={filter}
          onChange={e => setFilter(e.target.value)}
        >
          <option value="all">
            {t('All categories', '全部类别')}
          </option>

          {Object.entries(LABELS).map(([key, label]) => (
            <option value={key} key={key}>
              {label[zh ? 1 : 0]}
            </option>
          ))}
        </select>

        <button
          type="button"
          aria-pressed={focus}
          onClick={() => setFocus(!focus)}
        >
          {focus
            ? t('Show all connections', '显示全部关系')
            : t('Focus on selection', '聚焦选中节点')}
        </button>

        {!threeD && <>
        <button type="button"
          onClick={() => {
            setFit(false)
            setZoom(z => Math.max(0.5, z - 0.15))
          }}
          aria-label={t('Zoom out', '缩小')}
        >−</button>

        <span>{fit
          ? t('Auto fit', '自动适配')
          : `${Math.round(zoom * 100)}%`
        }</span>

        <button type="button"
          onClick={() => {
            setFit(false)
            setZoom(z => Math.min(2, z + 0.15))
          }}
          aria-label={t('Zoom in', '放大')}
        >+</button>

        <button type="button" onClick={() => {
          setFit(true)
          setZoom(1)
        }}>
          {t('Fit graph', '适配图谱')}
        </button>

        </>}

        <button type="button" onClick={() => {
          setFit(true)
          setZoom(1)
          setFilter('all')
          setQuery('')
          setFocus(false)
          setSelected('claim')
        }}>
          {t('Reset', '重置')}
        </button>

      </div>

      <div className="lkg-legend">
        {Object.entries(LABELS).map(([kind, label]) => (
          <button
            key={kind}
            type="button"
            aria-pressed={filter === kind}
            onClick={() =>
              setFilter(filter === kind ? 'all' : kind)
            }
          >
            <i style={{
              background: COLORS[kind as GraphKind]
            }}/>
            {label[zh ? 1 : 0]}
          </button>
        ))}
      </div>

      <div className="lkg-workspace">

        <div className="lkg-canvas">

          {threeD ? (
            <SceneBoundary
              fallback={<p>{t(
                '3D rendering unavailable. Switch to 2D.',
                '三维渲染不可用，请切换到二维。'
              )}</p>}
            >
              <Suspense fallback={<p>{t(
                'Loading 3D workspace…',
                '正在加载三维工作空间……'
              )}</p>}>
                <GraphUniverse
                  nodes={visible}
                  edges={visibleEdges}
                  selected={selected}
                  onSelect={setSelected}
                  zh={zh}
                />
              </Suspense>
            </SceneBoundary>
          ) : (
          <svg
            viewBox={`0 0 ${width} ${height}`}
            width={fit ? '100%' : width * zoom}
            height={fit ? undefined : height * zoom}
            style={fit ? { aspectRatio: `${width}/${height}` } : undefined}
            aria-label={t(
              'Interactive knowledge relationships',
              '交互式知识关系图'
            )}
          >

            <defs>
              <pattern
                id="lkg-dots"
                width="24"
                height="24"
                patternUnits="userSpaceOnUse"
              >
                <circle
                  cx="2" cy="2" r="0.8"
                  fill="#36555e"
                />
              </pattern>
            </defs>

            <rect width={width} height={height}
              fill="url(#lkg-dots)"/>

            {displayedLayers.map((group, i) => (
              <text
                key={group.index}
                x={(i + 0.5) * width /
                  Math.max(groups.length, 1)}
                y={25}
                textAnchor="middle"
                fontSize="13"
                fill="#91b5bc"
              >
                {headings[group.index]}
              </text>
            ))}

            {false && headings.map((heading, i) => (
              <text
                key={heading}
                x={110 + i * 220}
                y={25}
                textAnchor="middle"
                fontSize="14"
                fill="#779aa3"
              >
                {heading}
              </text>
            ))}

            {visibleEdges.map(edge => {
              const a = positions.get(edge.source)
              const b = positions.get(edge.target)

              if (!a || !b) return null

              const highlighted =
                edge.source === selected ||
                edge.target === selected

              const changed =
                edge.relation === 'DECISION_CHANGED'

              const mid = (a.x + b.x) / 2

              const path = a.x === b.x
                ? `M${a.x},${a.y} C${a.x+70},${a.y} ${b.x+70},${b.y} ${b.x},${b.y}`
                : `M${a.x},${a.y} C${mid},${a.y} ${mid},${b.y} ${b.x},${b.y}`

              return (
                <path
                  key={edge.id}
                  d={path}
                  fill="none"
                  stroke={
                    changed ? '#f0c77b' :
                    highlighted ? '#8ddcc9' : '#557b85'
                  }
                  strokeWidth={
                    changed || highlighted ? 2 : 1
                  }
                  opacity={
                    changed || highlighted ? 0.95 : 0.3
                  }
                  strokeDasharray={
                    changed ? '6 4' : undefined
                  }
                >
                  <title>{edge.relation}</title>
                </path>
              )
            })}

            {visible.map(node => {
              const p = positions.get(node.id)

              if (!p) return null

              const color = node.kind === 'decision' &&
                node.status === 'UNSUPPORTED'
                ? '#eda58d'
                : node.kind === 'decision' &&
                  node.status === 'UNKNOWN'
                  ? '#a1aab6'
                  : COLORS[node.kind]
              const isActive = selected === node.id

              return (
                <g
                  key={node.id}
                  className="lkg-node"
                  transform={`translate(${p.x},${p.y})`}
                  role="button"
                  tabIndex={0}
                  aria-label={
                    LABELS[node.kind][zh ? 1 : 0] +
                    ': ' + node.label
                  }
                  aria-pressed={isActive}
                  onClick={() => setSelected(node.id)}
                  onKeyDown={e => {
                    if (e.key === 'Enter' || e.key === ' ') {
                      e.preventDefault()
                      setSelected(node.id)
                    }
                  }}
                  opacity={
                    neighbors.has(node.id) ? 1 : 0.72
                  }
                >
                  <title>{node.label}</title>

                  <circle
                    r={isActive ? 34 : 27}
                    fill={color}
                    opacity={isActive ? 0.16 : 0.06}
                  />

                  <circle
                    r={isActive ? 20 : 15}
                    fill="#16333c"
                    stroke={color}
                    strokeWidth={isActive ? 2.8 : 1.4}
                  />

                  <circle r="4" fill={color}/>

                  <text
                    y="40"
                    textAnchor="middle"
                    fill="#dcecea"
                    fontSize="14"
                  >
                    {shorten(node.label)}
                  </text>

                  <text
                    y="56"
                    textAnchor="middle"
                    fill={color}
                    fontSize="11"
                  >
                    {shorten(
                      node.status ||
                      LABELS[node.kind][zh ? 1 : 0],
                      25
                    )}
                  </text>

                </g>
              )
            })}

          </svg>
          )}

          {visible.length === 0 && (
            <p className="lkg-empty">
              {t('No matching nodes.', '没有匹配的节点。')}
            </p>
          )}

        </div>

        <aside className="lkg-inspector">

          <div className="lkg-kicker">
            {t('NODE INSPECTOR', '节点检查器')}
          </div>

          {active && (
            <>
              <small style={{
                color: COLORS[active.kind]
              }}>
                {LABELS[active.kind][zh ? 1 : 0]}
              </small>

              <h3>{active.label}</h3>

              {active.status && (
                <div className="lkg-status">
                  {active.status}
                </div>
              )}

              {active.kind === 'source' && (
                <p>
                  {t('Evidence origin', '证据来源')}:
                  {' '}{String(active.data.source_origin ?? 'UNKNOWN')}
                </p>
              )}

              {typeof sourceText === 'string' && (
                <blockquote>{sourceText}</blockquote>
              )}

              {active.kind === 'source' &&
                typeof sourceText !== 'string' && (
                <p>{t(
                  'Original source text is not available in this investigation.',
                  '当前调查中没有完整原始证据文本。'
                )}</p>
              )}

              {typeof quote === 'string' && (
                <blockquote>{quote}</blockquote>
              )}

              <h4>{t(
                'Connected relationships',
                '关联关系'
              )} · {relations.length}</h4>

              <div className="lkg-relations">
                {relations.map(edge => {
                  const outgoing = edge.source === selected
                  const otherId = outgoing
                    ? edge.target
                    : edge.source

                  const other = graph.nodes.find(
                    n => n.id === otherId
                  )

                  return (
                    <button
                      type="button"
                      key={edge.id}
                      onClick={() => setSelected(otherId)}
                    >
                      <small>
                        {outgoing ? '→' : '←'} {edge.relation}
                      </small>
                      <strong>
                        {other?.label ?? otherId}
                      </strong>
                    </button>
                  )
                })}
              </div>

              <details>
                <summary>{t(
                  'Inspect original record',
                  '查看原始记录'
                )}</summary>
                <pre>
                  {JSON.stringify(active.data, null, 2)}
                </pre>
              </details>
            </>
          )}

        </aside>

      </div>

      <footer className="lkg-footer">

        <span>
          {visible.length}/{graph.nodes.length}
          {' '}{t('nodes visible', '可见节点')}
          {' · '}
          {visibleEdges.length}
          {' '}{t('visible relationships', '可见关系')}
        </span>

        <span>
          {t(
            'Model-derived relationships are not independent factual certification.',
            '模型推导关系不代表独立事实认证。'
          )}
        </span>

      </footer>

      {graph.diagnostics.length > 0 && (
        <details>
          <summary>
            {t('Graph diagnostics', '图谱诊断')}
            {' · '}{graph.diagnostics.length}
          </summary>
          <pre>{graph.diagnostics.join('\n')}</pre>
        </details>
      )}

    </section>
  )
}
