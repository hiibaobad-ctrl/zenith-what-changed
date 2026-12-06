import { motion, useReducedMotion } from 'framer-motion'

export default function PageTransition({
  title,
  subtitle,
  onComplete
}: {
  title: string
  subtitle: string
  onComplete: () => void
}) {
  const reduced = useReducedMotion()

  return (
    <motion.div
      className="zenith-transition"
      aria-hidden="true"
      initial={{ opacity: 1 }}
      animate={{ opacity: reduced ? 0 : [1, 1, 1, 0] }}
      transition={{
        duration: reduced ? 0 : 1.05,
        times: reduced ? undefined : [0, .28, .55, 1]
      }}
      onAnimationComplete={onComplete}
    >
      <div className="zenith-transition-grid"/>

      <motion.div
        className="zenith-portal"
        initial={{ scale: .2, rotate: -40 }}
        animate={{ scale: [ .2, 1, 2.8 ], rotate: 30 }}
        transition={{ duration: 1, ease: 'easeInOut' }}
      >
        <i/><i/><i/><i/>
      </motion.div>

      <motion.div
        className="zenith-transition-title"
        initial={{ opacity: 0, y: 25 }}
        animate={{ opacity: [0,1,1,0], y: [25,0,0,-20] }}
        transition={{ duration: 1 }}
      >
        <small>ZENITH / WHAT CHANGED?</small>
        <strong>{title}<em>.</em></strong>
        <p>{subtitle}</p>
      </motion.div>

      <motion.div
        className="zenith-light-sweep"
        initial={{ x: '-120vw' }}
        animate={{ x: '120vw' }}
        transition={{ duration: .85, ease: 'easeInOut' }}
      />
    </motion.div>
  )
}
