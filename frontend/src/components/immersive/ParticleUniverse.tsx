import { useMemo, useRef } from 'react'
import { Canvas, useFrame } from '@react-three/fiber'
import { useReducedMotion } from 'framer-motion'
import * as THREE from 'three'

export type UniverseMode = 'sphere' | 'helix' | 'network'

const COUNT = 14000

function noise(n: number) {
  const x = Math.sin(n * 127.1 + 311.7) * 43758.5453
  return x - Math.floor(x)
}

function createShape(mode: UniverseMode) {
  const points = new Float32Array(COUNT * 3)

  for (let i = 0; i < COUNT; i++) {
    const u = i / COUNT
    const a = i * Math.PI * (3 - Math.sqrt(5))
    const y = 1 - 2 * u
    const r = Math.sqrt(1 - y * y)

    let x1: number
    let y1: number
    let z1: number

    if (mode === 'helix') {
      const angle = u * Math.PI * 10 +
        (i % 2) * Math.PI

      x1 = Math.cos(angle) * 1.65
      y1 = (u - .5) * 5.6
      z1 = Math.sin(angle) * 1.65

    } else if (mode === 'network') {
      const cluster = i % 7
      const angle = cluster * Math.PI * 2 / 7
      const spread = .35 + noise(i) * .65

      x1 = Math.cos(angle) * 2.05 +
        r * Math.cos(a) * spread
      y1 = Math.sin(angle) * 2.05 +
        y * spread
      z1 = r * Math.sin(a) * spread

    } else {
      const wave = 2.65 +
        .12 * Math.sin(a * 2 + y * 9)

      x1 = wave * r * Math.cos(a)
      y1 = wave * y
      z1 = wave * r * Math.sin(a)
    }

    const jitter = mode === 'sphere' ? .04 : .20

    points[i * 3] =
      x1 + (noise(i * 3) - .5) * jitter

    points[i * 3 + 1] =
      y1 + (noise(i * 3 + 1) - .5) * jitter

    points[i * 3 + 2] =
      z1 + (noise(i * 3 + 2) - .5) * jitter
  }

  return points
}

function ParticleField({
  mode,
  paused
}: {
  mode: UniverseMode
  paused: boolean
}) {
  const cloud = useRef<THREE.Points>(null)

  const shapes = useMemo(() => ({
    sphere: createShape('sphere'),
    helix: createShape('helix'),
    network: createShape('network')
  }), [])

  const positions = useMemo(
    () => shapes.sphere.slice(),
    [shapes]
  )

  const colors = useMemo(() => {
    const output = new Float32Array(COUNT * 3)

    const palette = [
      '#dfff77',
      '#f0ffad',
      '#5deaff',
      '#ffffff',
      '#9dc14c'
    ].map(c => new THREE.Color(c))

    for (let i = 0; i < COUNT; i++) {
      const color =
        palette[Math.floor(
          ((Math.sin(i / COUNT * 25) + 1) / 2)
          * (palette.length - 1)
        )]

      output[i * 3] = color.r
      output[i * 3 + 1] = color.g
      output[i * 3 + 2] = color.b
    }

    return output
  }, [])

  useFrame((state, delta) => {
    if (!cloud.current) return

    const mesh = cloud.current
    const attribute = mesh.geometry
      .getAttribute('position') as THREE.BufferAttribute

    const target = shapes[mode]
    const current = attribute.array as Float32Array

    const speed = paused
      ? 1 : 1 - Math.exp(-delta * 3)

    for (let i = 0; i < current.length; i++) {
      current[i] += (target[i] - current[i]) * speed
    }

    attribute.needsUpdate = true

    if (!paused) {
      mesh.rotation.y += delta * .16

      const breath =
        1 + Math.sin(state.clock.elapsedTime * .8) * .035

      mesh.scale.setScalar(breath)

      mesh.rotation.x = THREE.MathUtils.lerp(
        mesh.rotation.x,
        state.pointer.y * .35,
        .035
      )

      mesh.position.x = THREE.MathUtils.lerp(
        mesh.position.x,
        state.pointer.x * .22,
        .035
      )
    }
  })

  return (
    <points ref={cloud} frustumCulled={false}>
      <bufferGeometry>
        <bufferAttribute
          attach="attributes-position"
          args={[positions, 3]}
        />
        <bufferAttribute
          attach="attributes-color"
          args={[colors, 3]}
        />
      </bufferGeometry>

      <pointsMaterial
        size={.043}
        vertexColors
        transparent
        opacity={.95}
        sizeAttenuation
        depthWrite={false}
        blending={THREE.AdditiveBlending}
      />
    </points>
  )
}

export default function ParticleUniverse({
  mode,
  paused
}: {
  mode: UniverseMode
  paused: boolean
}) {
  const reduced = useReducedMotion()

  return (
    <Canvas
      dpr={[1, 1.5]}
      camera={{
        position: [0, 0, 9.4],
        fov: 42
      }}
      gl={{
        antialias: true,
        alpha: true,
        powerPreference: 'high-performance'
      }}
      fallback={<div className="universe-fallback"/>}
    >
      <ParticleField
        mode={mode}
        paused={paused || Boolean(reduced)}
      />
    </Canvas>
  )
}
