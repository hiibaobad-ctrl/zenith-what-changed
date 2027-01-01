import { useEffect, useState } from 'react'
import { Sun, Moon } from 'lucide-react'
import { motion, useReducedMotion } from 'framer-motion'

type Theme = 'dark' | 'light'

export default function ThemeSwitcher({
  zh
}: {
  zh: boolean
}) {
  const reduced = useReducedMotion()

  const [theme, setTheme] = useState<Theme>(() => {
    try {
      return localStorage.getItem('zenith-theme') === 'light'
        ? 'light'
        : 'dark'
    } catch {
      return 'dark'
    }
  })

  useEffect(() => {
    document.documentElement.dataset.zenithTheme = theme

    try {
      localStorage.setItem('zenith-theme', theme)
    } catch {
      // Theme remains available for this session.
    }
  }, [theme])

  const dark = theme === 'dark'

  return (
    <motion.button
      type="button"
      className="zenith-theme-toggle"
      whileTap={reduced ? undefined : {scale: .92}}
      aria-label={dark
        ? zh ? '切换浅色模式' : 'Switch to light mode'
        : zh ? '切换深色模式' : 'Switch to dark mode'}
      title={dark
        ? zh ? '浅色模式' : 'Light mode'
        : zh ? '深色模式' : 'Dark mode'}
      onClick={() => setTheme(dark ? 'light' : 'dark')}
    >
      <motion.span
        key={theme}
        initial={reduced ? false : {
          rotate: -45,
          opacity: 0
        }}
        animate={{rotate: 0, opacity: 1}}
        transition={{duration: reduced ? 0 : .3}}
      >
        {dark ? <Sun size={19}/> : <Moon size={19}/>}
      </motion.span>
    </motion.button>
  )
}
