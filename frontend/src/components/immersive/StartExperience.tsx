import { motion, useReducedMotion } from 'framer-motion'
import {
  Play, Search, ArrowUpRight, Clock3,
  FileText, Network
} from 'lucide-react'

export default function StartExperience({
  zh,
  onDemo,
  onInvestigate
}: {
  zh: boolean
  onDemo: () => void
  onInvestigate: () => void
}) {
  const reduced = useReducedMotion()
  const t = (en: string, cn: string) => zh ? cn : en

  return (
    <section className="zenith-start-experience">
      <div className="start-heading">
        <small>
          {t('CHOOSE YOUR PATH', '选择探索路径')}
        </small>

        <h2>
          {t('Curiosity starts here.', '从好奇心出发。')}
        </h2>

        <p>
          {t(
            'Explore an existing example or investigate your own knowledge.',
            '探索现有案例，或调查你自己的知识。'
          )}
        </p>
      </div>

      <div className="start-paths">

        <motion.button
          type="button"
          className="start-path demo-path"
          onClick={onDemo}
          whileHover={reduced ? undefined : {y: -5}}
          whileTap={reduced ? undefined : {scale: .985}}
        >
          <div className="start-path-visual">
            <div className="start-orbit orbit-one"/>
            <div className="start-orbit orbit-two"/>
            <div className="start-orbit orbit-three"/>

            <div className="start-visual-core">
              <Play size={36}/>
            </div>

            <Clock3 className="start-float-icon first"/>
            <Network className="start-float-icon second"/>
          </div>

          <div className="start-path-copy">
            <small>
              {t('NO SETUP REQUIRED', '无需配置')}
            </small>

            <h3>
              {t('Try a guided example', '体验引导案例')}
            </h3>

            <p>
              {t(
                'Discover how the same circumstances can lead to different historical answers.',
                '发现相同条件如何产生不同的历史结论。'
              )}
            </p>

            <span className="start-path-action">
              {t('Explore the historical case', '探索历史案例')}
              <ArrowUpRight size={20}/>
            </span>
          </div>
        </motion.button>

        <motion.button
          type="button"
          className="start-path own-path"
          onClick={onInvestigate}
          whileHover={reduced ? undefined : {y: -5}}
          whileTap={reduced ? undefined : {scale: .985}}
        >
          <div className="start-path-visual">
            <div className="start-document document-back">
              <FileText size={60}/>
            </div>

            <div className="start-document document-front">
              <FileText size={60}/>
            </div>

            <div className="start-magnifier">
              <Search size={32}/>
            </div>
          </div>

          <div className="start-path-copy">
            <small>
              {t('YOUR OWN SOURCES', '使用自己的证据')}
            </small>

            <h3>
              {t('Investigate your knowledge', '调查你的知识')}
            </h3>

            <p>
              {t(
                'Bring a claim and its supporting sources. Build a model and explore when it applies.',
                '提供知识主张及支持证据，构建模型并探索其适用条件。'
              )}
            </p>

            <span className="start-path-action">
              {t('Create investigation', '创建调查')}
              <ArrowUpRight size={20}/>
            </span>
          </div>
        </motion.button>

      </div>
    </section>
  )
}
