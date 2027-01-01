import { useEffect, useState } from 'react'
import { Compass, Atom } from 'lucide-react'
import { motion, useReducedMotion } from 'framer-motion'

type Mode = 'guided' | 'research'

function readMode(): Mode {
  try {
    return localStorage.getItem('zenith-experience') === 'research'
      ? 'research'
      : 'guided'
  } catch {
    return 'guided'
  }
}

export default function ExperienceMode({
  zh,
  onModeChange
}: {
  zh: boolean
  onModeChange: (mode: Mode) => void
}) {
  const [mode, setMode] = useState<Mode>(readMode)
  const reduced = useReducedMotion()

  useEffect(() => {
    function synchronize() {
      setMode(readMode())
    }

    window.addEventListener(
      'zenith-interface-sync',
      synchronize
    )

    return () => {
      window.removeEventListener(
        'zenith-interface-sync',
        synchronize
      )
    }
  }, [])


  useEffect(() => {
    document.documentElement.dataset.zenithExperience = mode

    try {
      localStorage.setItem('zenith-experience', mode)
    } catch {
      // Keep session preference when storage is unavailable.
    }

    window.dispatchEvent(new Event('zenith-experience-change'))
  }, [mode])

  const options = [
    {
      value: 'guided' as const,
      label: zh ? '知识探索' : 'Explore',
      icon: Compass,
      description: zh
        ? '简洁的调查体验'
        : 'Simple, guided investigation'
    },
    {
      value: 'research' as const,
      label: zh ? '研究工作室' : 'Research Studio',
      icon: Atom,
      description: zh
        ? '查看高级科学分析'
        : 'Explore advanced scientific analysis'
    }
  ]

  return (
    <div
      className="zenith-experience-switch"
      role="group"
      aria-label={zh ? '体验模式' : 'Experience mode'}
    >
      {options.map(({value, label, icon: Icon, description}) => (
        <button
          key={value}
          type="button"
          aria-pressed={mode === value}
          title={description}
          onClick={() => {
              setMode(value)
              onModeChange(value)
            }}
        >
          {mode === value && (
            <motion.span
              className="experience-mode-indicator"
              layoutId="experience-mode-indicator"
              transition={{
                duration: reduced ? 0 : .25
              }}
            />
          )}

          <Icon size={16}/>
          <span>{label}</span>
        </button>
      ))}
    </div>
  )
}
