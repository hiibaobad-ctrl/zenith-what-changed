import { useMemo } from 'react'
import { Canvas } from '@react-three/fiber'
import { OrbitControls, Line } from '@react-three/drei'

type GraphNode = {
  id: string
  label: string
  kind: string
  status?: string
}

type GraphEdge = {
  id: string
  source: string
  target: string
  relation: string
}

type Point = [number, number, number]

const palette: Record<string, string> = {
  claim: '#398bff',
  source: '#61e8ff',
  assertion: '#b99aff',
  context: '#67bbff',
  decision: '#61efc3',
  version: '#f6f6ff',
  proposal: '#b99aff',
  review: '#ffcf83',
  granule: '#6ce4d4',
  evolution: '#ff9ccd',
  reduct: '#d2b5ff',
  verification: '#ffbc8e',
  registry: '#818cf8'
}

function nodeColor(node: GraphNode) {
  if (node.status === 'UNSUPPORTED') return '#ff789d'
  if (node.status === 'UNKNOWN') return '#a0a4b6'
  return palette[node.kind] ?? '#b99aff'
}

export default function GraphUniverse({
  nodes,
  edges,
  selected,
  onSelect,
  zh
}: {
  nodes: GraphNode[]
  edges: GraphEdge[]
  selected: string
  onSelect: (id: string) => void
  zh: boolean
}) {
  const positions = useMemo(() => {
    const result = new Map<string, Point>()
    const others = nodes.filter(n => n.kind !== 'claim')

    for (let i = 0; i < others.length; i++) {
      const y = 1 - 2 * (i + .5) / others.length
      const r = Math.sqrt(1 - y * y)
      const a = i * Math.PI * (3 - Math.sqrt(5))
      const radius = 3.5 + (i % 3) * .22

      result.set(others[i].id, [
        Math.cos(a) * r * radius,
        y * radius,
        Math.sin(a) * r * radius
      ])
    }

    nodes.filter(n => n.kind === 'claim')
      .forEach((node, i) => {
        result.set(node.id, [i * .6, 0, 0])
      })

    return result
  }, [nodes])

  return (
    <div className="v14-graph-universe">
      <div className="v14-graph-instructions">
        {zh
          ? '拖动旋转 · 滚动缩放 · 点击节点'
          : 'Drag to orbit · Scroll to zoom · Click a node'}
      </div>

      <Canvas
        dpr={[1, 1.5]}
        camera={{
          position: [0, 2, 12],
          fov: 48
        }}
        gl={{antialias: true, alpha: true}}
        fallback={
          <p>{zh
            ? '三维不可用，请切换到二维图谱。'
            : '3D unavailable. Switch to the 2D graph.'}</p>
        }
      >
        {edges.map(edge => {
          const a = positions.get(edge.source)
          const b = positions.get(edge.target)

          if (!a || !b) return null

          const active =
            selected === edge.source ||
            selected === edge.target

          return (
            <Line
              key={edge.id}
              points={[a,b]}
              color={
                edge.relation === 'DECISION_CHANGED'
                  ? '#ffcf83'
                  : active ? '#61e8ff' : '#66718b'
              }
              lineWidth={active ? 1.8 : .6}
              transparent
              opacity={active ? .9 : .20}
            />
          )
        })}

        {nodes.map(node => {
          const position = positions.get(node.id)
          if (!position) return null

          const active = selected === node.id
          const size = node.kind === 'claim' ? .23 : .13
          const color = nodeColor(node)

          return (
            <group key={node.id} position={position}>
              <mesh
                onClick={event => {
                  event.stopPropagation()
                  onSelect(node.id)
                }}
              >
                <sphereGeometry
                  args={[active ? size * 1.5 : size,24,24]}
                />
                <meshBasicMaterial color={color}/>
              </mesh>

              <mesh>
                <sphereGeometry args={[size * 2.1,16,16]}/>
                <meshBasicMaterial
                  color={color}
                  transparent
                  opacity={active ? .17 : .055}
                  depthWrite={false}
                />
              </mesh>
            </group>
          )
        })}

        <OrbitControls
          enableDamping
          dampingFactor={.08}
          minDistance={3}
          maxDistance={24}
        />
      </Canvas>

      <div className="v14-graph-selection">
        <label>
          {zh ? '选择节点' : 'Select a node'}
          <select
            value={nodes.some(n => n.id === selected)
              ? selected : ''}
            onChange={e => onSelect(e.target.value)}
          >
            <option value="" disabled>
              {zh ? '选择' : 'Choose'}
            </option>
            {nodes.map(node => (
              <option key={node.id} value={node.id}>
                {node.label}
              </option>
            ))}
          </select>
        </label>
      </div>
    </div>
  )
}
