import KnowledgeSculpture from './KnowledgeSculpture'
import {
  Component, Suspense, useState
} from 'react'
import type { ReactNode } from 'react'
import { motion, useReducedMotion } from 'framer-motion'
import {
  ArrowUpRight, ArrowRight, Pause, Play,
  Orbit, Clock3, Network
} from 'lucide-react'
import type { UniverseMode } from './ParticleUniverse'

export class SceneBoundary extends Component<
  { children: ReactNode; fallback: ReactNode },
  { failed: boolean }
> {
  state = { failed: false }

  static getDerivedStateFromError() {
    return { failed: true }
  }

  render() {
    return this.state.failed
      ? this.props.fallback
      : this.props.children
  }
}

export default function ImmersiveHero({
  zh,
  onInvestigate,
  onCompare
}: {
  zh: boolean
  onInvestigate: () => void
  onCompare: () => void
}) {
  const t = (en: string, cn: string) => zh ? cn : en
  const [mode, setMode] =
    useState<UniverseMode>('sphere')
  const [paused, setPaused] = useState(false)
  const reduced = useReducedMotion()

  const modes = [
    {
      id: 'sphere' as const,
      icon: Orbit,
      name: t('Knowledge', '知识'),
      text: t(
        'Knowledge is interconnected.',
        '知识彼此关联。'
      )
    },
    {
      id: 'helix' as const,
      icon: Clock3,
      name: t('Evolution', '演化'),
      text: t(
        'Knowledge evolves over time.',
        '知识随时间演化。'
      )
    },
    {
      id: 'network' as const,
      icon: Network,
      name: t('Evidence', '证据'),
      text: t(
        'Conclusions depend on evidence.',
        '结论依赖证据。'
      )
    }
  ]

  const current = modes.find(m => m.id === mode)!

  return (
    <section className="v14-hero">
      <div className="v14-hero-visual" aria-hidden="true">
        <SceneBoundary
          fallback={<div className="universe-fallback"/>}
        >
          <Suspense
            fallback={<div className="universe-fallback"/>}
          >

<div className="homepage-sculpture">
  <KnowledgeSculpture
    zh={zh}
    view="discover"
    mode={mode}
    paused={paused}
  />
</div>

          </Suspense>
        </SceneBoundary>
      </div>

      <div className="v14-hero-grid"/>
      <div className="v14-hero-gradient"/>

      <motion.div
        className="v14-hero-copy"
        initial={reduced ? false : {opacity: 0, y: 30}}
        animate={{opacity: 1, y: 0}}
        transition={{duration: .65}}
      >
        <div className="v14-edition">
          <i/>
          ZENITH / KNOWLEDGE INTELLIGENCE
        </div>

        <h1>
          {t('Knowledge', '知识')}
          <br/>
          {t('never stands', '从未停止')}
          <br/>
          <em>{t('still.', '演化。')}</em>
        </h1>

        <p>{t(
          'Yesterday’s answer may not apply today. Discover what changed, explore the context and trace the evidence.',
          '昨天的答案未必适用于今天。发现知识的变化，探索适用条件，并追溯原始证据。'
        )}</p>

        <div className="v14-hero-actions">
          <button
            className="v14-main-cta"
            onClick={onInvestigate}
          >
            {t('Start investigating', '开始知识调查')}
            <ArrowUpRight size={20}/>
          </button>

          <button
            className="v14-text-cta"
            onClick={onCompare}
          >
            {t('Explore a real case', '探索真实案例')}
            <ArrowRight size={17}/>
          </button>
        </div>
      </motion.div>

      <div className="v14-universe-caption">
        <span>0{modes.findIndex(m => m.id === mode) + 1}</span>

        <motion.div
          key={mode}
          initial={reduced ? false : {opacity: 0, y: 8}}
          animate={{opacity: 1, y: 0}}
        >
          <strong>{current.name}</strong>
          <small>{current.text}</small>
        </motion.div>
      </div>

      <div className="v14-universe-controls">
        {modes.map(item => (
          <button
            key={item.id}
            type="button"
            aria-pressed={mode === item.id}
            onClick={() => setMode(item.id)}
          >
            <item.icon size={17}/>
            {item.name}
          </button>
        ))}

        <button
          type="button"
          aria-label={paused
            ? t('Resume animation', '继续动画')
            : t('Pause animation', '暂停动画')}
          aria-pressed={paused}
          onClick={() => setPaused(p => !p)}
        >
          {paused
            ? <Play size={16}/>
            : <Pause size={16}/>}
        </button>
      </div>

      <div className="v14-visual-label">
        {t(
          'Generative 3D visualization',
          '生成式三维视觉'
        )}
      </div>
    </section>
  )
}
