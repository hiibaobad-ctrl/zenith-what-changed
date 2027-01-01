import { useMemo, useRef } from 'react'
import { Canvas, useFrame } from '@react-three/fiber'
import { useReducedMotion } from 'framer-motion'
import * as THREE from 'three'

type Mode = 'sphere' | 'helix' | 'network'

type Props = {
  zh: boolean
  view: string
  mode?: Mode
  paused?: boolean
}

const COUNT = 14000
const TAU = Math.PI * 2

function random(i: number) {
  const n = Math.sin(i * 127.1 + 311.7) * 43758.5453
  return n - Math.floor(n)
}

function positionFor(
  i: number,
  count: number,
  mode: Mode
): THREE.Vector3 {
  const u = (i + .5) / count
  const a = i * 2.399963
  const y = 1 - 2 * u
  const r = Math.sqrt(1 - y * y)

  if (mode === 'helix') {
    const angle = u * TAU * 2.3 + (i % 2) * Math.PI
    const spread = (random(i + 19) - .5) * .23

    if (i % 5 === 0) {
      const bridge = random(i + 90) * 2 - 1

      return new THREE.Vector3(
        Math.cos(angle) * bridge * 1.12,
        (u - .5) * 4.4,
        Math.sin(angle) * bridge * 1.12
      )
    }

    return new THREE.Vector3(
      Math.cos(angle) * (1.12 + spread),
      (u - .5) * 4.4,
      Math.sin(angle) * (1.12 + spread)
    )
  }

  if (mode === 'network') {
    const cluster = i % 7

    const angle = cluster * TAU / 7

    const distance = cluster === 0 ? 0 : 1.85

    const size = cluster === 0 ? .72 : .46

    return new THREE.Vector3(
      Math.cos(angle) * distance +
        Math.cos(a) * r * size,
      Math.sin(angle) * distance +
        y * size,
      Math.sin(a) * r * size +
        Math.sin(angle * 2) * .45
    )
  }

  const wave =
    Math.sin(a * 3 + y * 10) * .16 +
    Math.cos(a * 5 - y * 7) * .08

  const radius = 1.7 + wave + random(i) * .15

  return new THREE.Vector3(
    Math.cos(a) * r * radius,
    y * radius,
    Math.sin(a) * r * radius
  )
}

const particleVertex = `
  attribute vec3 color;
  varying vec3 vColor;

  void main() {
    vColor = color;

    vec4 mv = modelViewMatrix *
      vec4(position, 1.0);

    gl_PointSize = 17.0 / max(1.0, -mv.z);

    gl_Position = projectionMatrix * mv;
  }
`

const particleFragment = `
  varying vec3 vColor;

  void main() {
    float d = length(gl_PointCoord - vec2(.5));

    if (d > .5) discard;

    float halo = exp(-d*d*18.0);
    float core = exp(-d*d*100.0);

    gl_FragColor = vec4(
      vColor * halo + vec3(core*.65),
      halo*.82
    );
  }
`

function MorphingField({
  mode,
  paused,
  reduced
}: {
  mode: Mode
  paused: boolean
  reduced: boolean
}) {
  const field = useRef<THREE.Points>(null)

  const geometry = useMemo(() => {
    const g = new THREE.BufferGeometry()

    const positions = new Float32Array(COUNT * 3)
    const colors = new Float32Array(COUNT * 3)

    const palette = [
      new THREE.Color('#168bff'),
      new THREE.Color('#42dfff'),
      new THREE.Color('#8594ff'),
      new THREE.Color('#def9ff')
    ]

    for (let i = 0; i < COUNT; i++) {
      const p = positionFor(i, COUNT, 'sphere')
      const c = palette[Math.floor(random(i+8)*4)]

      positions.set([p.x,p.y,p.z], i*3)
      colors.set([c.r,c.g,c.b],i*3)
    }

    g.setAttribute(
      'position',
      new THREE.BufferAttribute(positions,3)
    )

    g.setAttribute(
      'color',
      new THREE.BufferAttribute(colors,3)
    )

    return g
  }, [])

  const target = useMemo(() => {
    const positions = new Float32Array(COUNT*3)

    for (let i = 0; i < COUNT; i++) {
      const p = positionFor(i,COUNT,mode)

      positions.set([p.x,p.y,p.z],i*3)
    }

    return positions
  }, [mode])

  useFrame((state, delta) => {
    const attribute = geometry.getAttribute('position')
    const values = attribute.array as Float32Array

    const speed = reduced
      ? 1
      : 1 - Math.exp(-delta * 4.2)

    for (let i = 0; i < values.length; i++) {
      values[i] += (target[i] - values[i]) * speed
    }

    attribute.needsUpdate = true

    if (field.current && !paused && !reduced) {
      field.current.rotation.y += delta * .13

      field.current.rotation.x = THREE.MathUtils.lerp(
        field.current.rotation.x,
        state.pointer.y * .12,
        .035
      )
    }
  })

  return (
    <points ref={field} geometry={geometry} frustumCulled={false}>
      <shaderMaterial
        vertexShader={particleVertex}
        fragmentShader={particleFragment}
        transparent
        depthWrite={false}
        blending={THREE.AdditiveBlending}
      />
    </points>
  )
}

function GlowNode({
  position,
  color,
  radius = .045
}: {
  position: THREE.Vector3
  color: string
  radius?: number
}) {
  return (
    <group position={position}>
      <mesh>
        <sphereGeometry args={[radius,20,20]}/>
        <meshBasicMaterial color={color}/>
      </mesh>

      <mesh>
        <sphereGeometry args={[radius*1.8,16,16]}/>
        <meshBasicMaterial
          color={color}
          transparent
          opacity={.12}
          depthWrite={false}
          blending={THREE.AdditiveBlending}
        />
      </mesh>

      <mesh>
        <sphereGeometry args={[radius*3.4,16,16]}/>
        <meshBasicMaterial
          color={color}
          transparent
          opacity={.035}
          depthWrite={false}
          blending={THREE.AdditiveBlending}
        />
      </mesh>
    </group>
  )
}

function Connections({mode}: {mode: Mode}) {
  const nodes = useMemo(() => {
    return Array.from(
      {length:84},
      (_,i) => positionFor(i,84,mode)
    )
  }, [mode])

  const edges = useMemo(() => {
    const points: number[] = []

    nodes.forEach((a,i) => {
      nodes.forEach((b,j) => {
        if (
          j > i &&
          a.distanceTo(b) <
            (mode === 'network' ? .7 : .9)
        ) {
          points.push(
            a.x,a.y,a.z,
            b.x,b.y,b.z
          )
        }
      })

      if (mode === 'network' && i % 4 === 0) {
        points.push(0,0,0,a.x,a.y,a.z)
      }
    })

    const g = new THREE.BufferGeometry()

    g.setAttribute(
      'position',
      new THREE.Float32BufferAttribute(points,3)
    )

    return g
  }, [nodes,mode])

  return (
    <group>
      <lineSegments geometry={edges}>
        <lineBasicMaterial
          color="#49bfff"
          transparent
          opacity={.37}
          depthWrite={false}
          blending={THREE.AdditiveBlending}
        />
      </lineSegments>

      {nodes.map((p,i) => (
        <GlowNode
          key={i}
          position={p}
          color={[
            '#47e5ff',
            '#77baff',
            '#ac99ff',
            '#e4faff'
          ][i%4]}
          radius={i%9===0?.072:.026}
        />
      ))}
    </group>
  )
}

function Ribbon({
  radius,
  tilt,
  color
}: {
  radius: number
  tilt: [number,number,number]
  color: string
}) {
  return (
    <group rotation={tilt}>

      <mesh>
        <ringGeometry
          args={[radius-.16,radius+.16,200]}
        />

        <shaderMaterial
          side={THREE.DoubleSide}
          transparent
          depthWrite={false}
          blending={THREE.AdditiveBlending}
          uniforms={{
            glow: {value:new THREE.Color(color)},
            radius: {value:radius}
          }}
          vertexShader={`
            varying vec2 p;

            void main() {
              p = position.xy;

              gl_Position =
                projectionMatrix *
                modelViewMatrix *
                vec4(position,1.0);
            }
          `}
          fragmentShader={`
            varying vec2 p;
            uniform vec3 glow;
            uniform float radius;

            void main() {
              float a = atan(p.y,p.x);

              float d =
                abs(length(p)-radius)/.16;

              float light =
                pow(.5+.5*cos(a*2.0+.7),2.0);

              float edge = pow(d,7.0);

              gl_FragColor = vec4(
                glow*(.7+light),
                (.04+edge*.24)*light
              );
            }
          `}
        />
      </mesh>

      <mesh>
        <torusGeometry
          args={[radius+.16,.008,8,200]}
        />
        <meshBasicMaterial
          color={color}
          transparent
          opacity={.5}
          depthWrite={false}
          blending={THREE.AdditiveBlending}
        />
      </mesh>

    </group>
  )
}

function HolographicCore() {
  return (
    <mesh>
      <sphereGeometry args={[.66,64,64]}/>

      <shaderMaterial
        transparent
        depthWrite={false}
        vertexShader={`
          varying vec3 n;
          varying vec3 v;

          void main() {
            vec4 mv =
              modelViewMatrix * vec4(position,1.0);

            n = normalize(normalMatrix * normal);
            v = normalize(-mv.xyz);

            gl_Position = projectionMatrix * mv;
          }
        `}
        fragmentShader={`
          varying vec3 n;
          varying vec3 v;

          void main() {
            float rim = pow(
              1.0-abs(dot(normalize(n),normalize(v))),
              2.2
            );

            vec3 color = mix(
              vec3(.012,.035,.12),
              vec3(.03,.55,1.0),
              rim
            );

            color += vec3(.1,.6,1.0)*rim;

            gl_FragColor = vec4(color,.97);
          }
        `}
      />
    </mesh>
  )
}

function GlassTile({
  position,
  rotation,
  variant
}: {
  position: [number,number,number]
  rotation: [number,number,number]
  variant: number
}) {
  return (
    <group position={position} rotation={rotation}>

      <mesh>
        <boxGeometry args={[.75,.48,.018]}/>

        <meshBasicMaterial
          color="#174b91"
          transparent
          opacity={.28}
          depthWrite={false}
        />
      </mesh>

      <mesh position={[0,0,.015]}>
        <planeGeometry args={[.75,.48]}/>

        <shaderMaterial
          transparent
          depthWrite={false}
          vertexShader={`
            varying vec2 q;
            void main() {
              q = uv;
              gl_Position = projectionMatrix *
                modelViewMatrix * vec4(position,1.0);
            }
          `}
          fragmentShader={`
            varying vec2 q;
            void main() {
              vec2 p = abs(q-.5);

              float edge = smoothstep(
                .44,.5,max(p.x,p.y)
              );

              vec3 c = mix(
                vec3(.025,.08,.20),
                vec3(.25,.65,1.0),
                edge
              );

              gl_FragColor =
                vec4(c,.20+edge*.55);
            }
          `}
        />
      </mesh>

      {Array.from({length:5},(_,i) => (
        <mesh
          key={i}
          position={variant===0
            ? [0,.14-i*.067,.025]
            : [
              -.25+i*.12,
              -.16+(.06+i*.055)/2,
              .025
            ]}
        >
          <boxGeometry
            args={variant===0
              ? [.48-i*.045,.012,.005]
              : [.065,.06+i*.055,.005]}
          />

          <meshBasicMaterial
            color={i%2===0?'#58caff':'#5289ff'}
            transparent
            opacity={.7}
          />
        </mesh>
      ))}

    </group>
  )
}

function SculptureScene({
  mode,
  paused,
  reduced
}: {
  mode: Mode
  paused: boolean
  reduced: boolean
}) {
  const group = useRef<THREE.Group>(null)
  const orbiting = useRef<THREE.Group>(null)
  const time = useRef(0)

  useFrame((_,delta) => {
    if (paused || reduced) return

    time.current += delta

    if (group.current) {
      group.current.position.y =
        Math.sin(time.current*.8)*.045
    }

    if (orbiting.current) {
      orbiting.current.rotation.y += delta*.09
    }
  })

  return (
    <group ref={group}>

      <MorphingField
        mode={mode}
        paused={paused}
        reduced={reduced}
      />

      <group ref={orbiting}>
        <Connections mode={mode}/>
      </group>

      {mode !== 'helix' && <HolographicCore/>}

      {mode === 'sphere' && (
        <>
          <Ribbon
            radius={2.18}
            tilt={[1.15,.35,.15]}
            color="#38d9ff"
          />

          <Ribbon
            radius={2.57}
            tilt={[1.34,-.3,-.25]}
            color="#526dff"
          />
        </>
      )}

      {mode === 'helix' && (
        <>
          <Ribbon
            radius={1.58}
            tilt={[Math.PI/2,0,0]}
            color="#38d9ff"
          />

          <group position={[0,-2.25,0]}>
            <Ribbon
              radius={1.25}
              tilt={[Math.PI/2,0,0]}
              color="#526dff"
            />
          </group>
        </>
      )}

      {mode === 'network' && (
        <Ribbon
          radius={2.6}
          tilt={[.25,0,0]}
          color="#398bff"
        />
      )}

      {mode === 'sphere' && (
        <>
          <GlassTile
            position={[-2.3,1.45,0]}
            rotation={[.12,.35,-.2]}
            variant={0}
          />

          <GlassTile
            position={[2.25,1.5,0]}
            rotation={[.1,-.3,.17]}
            variant={1}
          />

          <GlassTile
            position={[-2.15,-1.65,.1]}
            rotation={[.15,.3,-.2]}
            variant={1}
          />

          <GlassTile
            position={[2.2,-1.55,.1]}
            rotation={[.1,-.3,.17]}
            variant={0}
          />
        </>
      )}

    </group>
  )
}

export default function KnowledgeSculpture({
  zh,
  view,
  mode,
  paused = false
}: Props) {
  const reduced = useReducedMotion()

  const active: Mode =
    mode ?? (
      view === 'compare'
        ? 'helix'
        : view === 'verify'
          ? 'network'
          : 'sphere'
    )

  const labels = {
    sphere: zh
      ? ['你的问题','相关条件','关键证据','知识推理','知识变化']
      : ['Your question','Context','Key evidence','Reasoning','What changed?'],

    helix: zh
      ? ['知识演化','早期知识','更新证据','条件变化','后期知识']
      : ['Evolution','Earlier knowledge','New evidence','Changed context','Later knowledge'],

    network: zh
      ? ['知识主张','原始文档','支持证据','适用条件','结论']
      : ['Claim','Documents','Evidence','Conditions','Conclusion']
  }[active]

  return (
    <div
      className="knowledge-sculpture sculpture-v2"
      data-mode={active}
    >
      <div className="sculpture-atmosphere"/>

      <Canvas
        dpr={[1,1.5]}
        camera={{
          position:[0,0,9.8],
          fov:42
        }}
        gl={{
          alpha:true,
          antialias:true,
          powerPreference:'high-performance'
        }}
        fallback={
          <div className="sculpture-fallback">✦</div>
        }
      >
        <SculptureScene
          mode={active}
          paused={paused}
          reduced={Boolean(reduced)}
        />
      </Canvas>

      <div
        className="sculpture-center"
        key={active+'-center'}
      >
        <span>✦</span>
        <strong>{labels[0]}</strong>
      </div>

      <div className="sculpture-tag tag-one">
        <span>◇</span>{labels[1]}
      </div>

      <div className="sculpture-tag tag-two">
        <span>▤</span>{labels[2]}
      </div>

      <div className="sculpture-tag tag-three">
        <span>⌘</span>{labels[3]}
      </div>

      <div className="sculpture-tag tag-four">
        <span>↗</span>{labels[4]}
      </div>

      <small className="sculpture-caption">
        {zh
          ? '概念性三维可视化'
          : 'Conceptual 3D visualization'}
      </small>
    </div>
  )
}
