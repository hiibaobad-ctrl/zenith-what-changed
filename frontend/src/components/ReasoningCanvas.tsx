import EvidenceQuote from './EvidenceQuote'
import { useEffect, useMemo, useState } from 'react'
import {
  ReactFlow,
  Background,
  Controls,
  MiniMap,
  useNodesState,
  Position
} from '@xyflow/react'
import type { Node, Edge } from '@xyflow/react'
import { Network, MousePointer2, ArrowUpRight } from 'lucide-react'
import '@xyflow/react/dist/style.css'

interface EvidenceSource {
  id: string
  title: string
  url: string
  quotes: string[]
  excluded: boolean
}

interface Props {
  date: string
  loan: string
  outcome: string
  supported: boolean
  sources: EvidenceSource[]
  zh?: boolean
}

export default function ReasoningCanvas({
  date,
  loan,
  outcome,
  supported,
  sources,
  zh = false
}: Props) {
  const [selectedId, setSelectedId] =
    useState<string | null>(null)

  const t = (en: string, cn: string) => zh ? cn : en

  const graph = useMemo(() => {
    const nodes: Node[] = []
    const edges: Edge[] = []

    const style = {
      borderRadius: 10,
      padding: 12,
      width: 190,
      fontSize: 12,
      fontWeight: 600,
      background: '#18181b',
      color: '#f5f5f7',
      border: '1px solid #45454a'
    }

    nodes.push({
      id: 'context',
      position: { x: 220, y: 20 },
      data: {
        label: zh ? '历史案例条件' : 'Historical case context'
      },
      style: {
        ...style,
        background: '#242b18',
        color: '#f5f5f7'
      },
      sourcePosition: Position.Bottom
    })

    nodes.push({
      id: 'date',
      position: { x: 65, y: 125 },
      data: { label: date },
      style,
      sourcePosition: Position.Bottom,
      targetPosition: Position.Top
    })

    nodes.push({
      id: 'loan',
      position: { x: 375, y: 125 },
      data: {
        label: loan === 'commercial'
          ? zh ? '商业住房贷款' : 'Commercial mortgage'
          : loan === 'provident_fund'
          ? zh ? '住房公积金贷款' : 'Provident fund'
          : zh ? '未指定' : 'Unspecified'
      },
      style,
      sourcePosition: Position.Bottom,
      targetPosition: Position.Top
    })

    edges.push(
      {
        id: 'context-date',
        source: 'context',
        target: 'date'
      },
      {
        id: 'context-loan',
        source: 'context',
        target: 'loan'
      }
    )

    sources.forEach((source, i) => {
      const id = `source-${source.id}`

      nodes.push({
        id,
        position: {
          x: 220 + (i - (sources.length - 1) / 2) * 235,
          y: 240
        },
        data: {
          label: `${source.excluded ? '⊘ ' : ''}${source.title}`
        },
        style: {
          ...style,
          background: source.excluded ? '#30251a' : '#17272b',
          border: source.excluded
            ? '2px dashed #ffcc88'
            : '1px solid #61e8ff',
          opacity: source.excluded ? 0.65 : 1
        },
        sourcePosition: Position.Bottom,
        targetPosition: Position.Top
      })

      edges.push(
        {
          id: `date-${id}`,
          source: 'date',
          target: id
        },
        {
          id: `loan-${id}`,
          source: 'loan',
          target: id
        },
        {
          id: `${id}-outcome`,
          source: id,
          target: 'outcome',
          animated: supported && !source.excluded,
          style: {
            stroke: source.excluded ? '#ffcc88' : '#61e8ff',
            strokeDasharray: source.excluded ? '5 5' : undefined
          }
        }
      )
    })

    if (sources.length === 0) {
      nodes.push({
        id: 'missing-evidence',
        position: { x: 220, y: 240 },
        data: {
          label: zh ? '缺少已记录证据' : 'No recorded evidence'
        },
        style: {
          ...style,
          border: '2px dashed #ffcc88',
          background: '#30251a'
        },
        sourcePosition: Position.Bottom,
        targetPosition: Position.Top
      })

      edges.push(
        {
          id: 'date-missing',
          source: 'date',
          target: 'missing-evidence'
        },
        {
          id: 'loan-missing',
          source: 'loan',
          target: 'missing-evidence'
        },
        {
          id: 'missing-outcome',
          source: 'missing-evidence',
          target: 'outcome'
        }
      )
    }

    nodes.push({
      id: 'outcome',
      position: { x: 220, y: 380 },
      data: { label: outcome },
      style: {
        ...style,
        background: supported ? '#242b18' : '#30251a',
        color: supported ? '#f5f5f7' : '#ffcc88',
        border: supported
          ? '1px solid #61e8ff'
          : '2px dashed #ffcc88'
      },
      targetPosition: Position.Top
    })

    return { nodes, edges }
  }, [date, loan, outcome, supported, sources, zh])

  const [nodes, setNodes, onNodesChange] =
    useNodesState(graph.nodes)

  useEffect(() => {
    setNodes(graph.nodes)
  }, [graph, setNodes])

  const selected = sources.find(
    s => `source-${s.id}` === selectedId
  )

  return (
    <section className="panel reasoning-canvas" id="canvas">
      <div className="eyebrow">
        {t("ATGR / REASONING CANVAS", "ATGR / 推理画布")}
      </div>

      <div className="scientific-heading">
        <Network size={26}/>
        <h2>{t('Interactive Reasoning Canvas', '交互式推理画布')}</h2>
      </div>

      <p>{t(
        'Inspect how recorded conditions and evidence connect to the historical outcome.',
        '查看已记录条件和证据如何连接到历史结论。'
      )}</p>

      <div className="canvas-label">
        {t(
          'Saved evidence dependency visualization · Not live ATGR output',
          '已保存的证据依赖可视化 · 非实时 ATGR 输出'
        )}
      </div>

      <div className="flow-container">
        <ReactFlow

          nodes={nodes}
          edges={graph.edges}
          onNodesChange={onNodesChange}
          onNodeClick={(_, node) => setSelectedId(node.id)}
          nodesConnectable={false}
          edgesReconnectable={false}
          deleteKeyCode={null}
          fitView
          minZoom={0.2}
          maxZoom={2}
        >
          <Background gap={24} size={1} color="#303034"/>
          <Controls showInteractive={false}/>
          <MiniMap
            pannable
            zoomable
            nodeColor="#dfff77"
            maskColor="rgba(8,8,9,0.7)"
            bgColor="#111113"
          />
        </ReactFlow>
      </div>

      {selected ? (
        <div className="canvas-inspector">
          <div className="eyebrow">
            {t("EVIDENCE INSPECTOR", "证据检查器")}
          </div>

          <h3>{selected.title}</h3>

          <small>
            {selected.excluded
              ? t('Excluded source', '已排除来源')
              : t('Recorded supporting source', '已记录的支持来源')}
          </small>

          {selected.quotes.map((quote, i) => (
            <EvidenceQuote key={i} quote={quote} zh={zh}/>
          ))}

          <a
            className="source-link"
            href={selected.url}
            target="_blank"
            rel="noreferrer"
          >
            {t('Inspect original source', '查看原始来源')}
            <ArrowUpRight size={16}/>
          </a>
        </div>
      ) : (
        <div className="canvas-hint">
          <MousePointer2 size={17}/>
          {t(
            'Click an evidence node to inspect its supporting passages.',
            '点击证据节点以查看对应的证据片段。'
          )}
        </div>
      )}
    </section>
  )
}
