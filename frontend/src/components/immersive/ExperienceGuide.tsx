import KnowledgeSculpture from './KnowledgeSculpture'
import { motion, useReducedMotion } from 'framer-motion'
import {
  ArrowRight, Compass, Search,
  Clock3, ShieldCheck
} from 'lucide-react'

export type ExperienceView =
  'discover' | 'studio' | 'compare' | 'verify'

export const experience = {
  discover: {
    icon: Compass,
    en: 'Home',
    cn: '首页',
    subtitle: 'Discover a new way to understand knowledge.',
    subtitleCn: '发现理解知识的新方式。'
  },
  studio: {
    icon: Search,
    en: 'Investigate',
    cn: '知识调查',
    subtitle: 'Bring your own claim and supporting sources.',
    subtitleCn: '提供你自己的知识主张及支持证据。'
  },
  compare: {
    icon: Clock3,
    en: 'Time Machine',
    cn: '知识时光机',
    subtitle: 'See how a historical answer changes.',
    subtitleCn: '观察历史答案如何发生变化。'
  },
  verify: {
    icon: ShieldCheck,
    en: 'Evidence Explorer',
    cn: '证据探索',
    subtitle: 'Trace the evidence behind the historical answer.',
    subtitleCn: '追溯历史答案背后的证据。'
  }
}

export default function ExperienceGuide({
  view,
  zh,
  navigate
}: {
  view: ExperienceView
  zh: boolean
  navigate: (view: ExperienceView) => void
}) {
  const t = (en: string, cn: string) => zh ? cn : en
  const reduced = useReducedMotion()

  const content = {
    discover: {
      number: '01',
      title: t(
        'Start with a question.',
        '从一个问题开始。'
      ),
      description: t(
        'Investigate your own knowledge or explore our prepared historical example.',
        '调查你自己的知识，或探索我们准备的历史案例。'
      ),
      steps: [
        t('Bring a claim', '提供知识主张'),
        t('Explore its context', '探索适用条件'),
        t('Trace the evidence', '追溯证据')
      ],
      action: t('Try the historical example', '体验历史案例'),
      next: 'compare' as const
    },
    studio: {
      number: '02',
      title: t(
        'Investigate your own knowledge.',
        '调查你自己的知识。'
      ),
      description: t(
        'Provide a claim and its supporting sources. Review the proposed model before running contextual reasoning.',
        '提供知识主张及支持证据，审查候选模型后进行上下文推理。'
      ),
      steps: [
        t('Add your sources', '添加证据来源'),
        t('Review the model', '审查知识模型'),
        t('Explore the results', '探索分析结果')
      ],
      action: t('See a prepared example instead', '查看预设案例'),
      next: 'compare' as const
    },
    compare: {
      number: '03',
      title: t(
        'Same circumstances. Different times.',
        '相同条件，不同时间。'
      ),
      description: t(
        'Explore our saved Beijing housing policy case. Select a loan category and compare two historical dates.',
        '探索已保存的北京住房政策案例。选择贷款类型并比较两个历史日期。'
      ),
      steps: [
        t('Choose the loan category', '选择贷款类型'),
        t('Compare the two outcomes', '比较两个结论'),
        t('Inspect the original evidence', '检查原始证据')
      ],
      action: t('Explore the evidence', '探索证据'),
      next: 'verify' as const
    },
    verify: {
      number: '04',
      title: t(
        'Every conclusion has a story.',
        '每个结论都有其依据。'
      ),
      description: t(
        'Inspect saved historical evidence. Try excluding a source to see how the local dependency simulation responds.',
        '检查已保存的历史证据，尝试排除证据来源，观察本地依赖模拟的变化。'
      ),
      steps: [
        t('Choose a historical context', '选择历史条件'),
        t('Inspect source connections', '检查证据关联'),
        t('Challenge the conclusion', '挑战结论')
      ],
      action: t('Investigate your own claim', '调查你自己的主张'),
      next: 'studio' as const
    }
  }[view]



  return (
    <motion.section
      className="experience-guide"
      initial={reduced ? false : {opacity:0,y:20}}
      animate={{opacity:1,y:0}}
      transition={{duration: reduced ? 0 : .6}}
    >
      <div className="experience-guide-main">
        <div className="experience-guide-kicker">
          <span>{content.number}</span>
          {t('YOUR NEXT STEP','你的下一步')}
        </div>

        <h2>{content.title}</h2>
        <p>{content.description}</p>

        <div className="experience-steps">
          {content.steps.map((step,i)=>(
            <motion.div
              key={step}
              initial={reduced ? false : {opacity:0,x:-12}}
              animate={{opacity:1,x:0}}
              transition={{
                delay: reduced ? 0 : i * .12
              }}
            >
              <span>0{i+1}</span>
              {step}
            </motion.div>
          ))}
        </div>

        <button
          className="experience-next"
          onClick={()=>navigate(content.next)}
        >
          {content.action}
          <ArrowRight size={17}/>
        </button>
      </div>

      <div className="experience-visual" aria-hidden="true">
          <KnowledgeSculpture zh={zh} view={view}/>
        </div>
    </motion.section>
  )
}
