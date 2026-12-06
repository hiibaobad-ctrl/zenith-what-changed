import { useEffect, useRef, useState } from 'react'
import type { ReactNode } from 'react'
import { Atom, ChevronDown } from 'lucide-react'

export default function AdvancedDisclosure({
  children,
  zh,
  title
}: {
  children: ReactNode
  zh: boolean
  title?: string
}) {
  const ref = useRef<HTMLDetailsElement>(null)

  const [open, setOpen] = useState(() =>
    document.documentElement.dataset.zenithExperience
      === 'research'
  )

  useEffect(() => {
    function update() {
      setOpen(
        document.documentElement.dataset.zenithExperience
          === 'research'
      )
    }

    update()

    window.addEventListener(
      'zenith-experience-change',
      update
    )

    return () => {
      window.removeEventListener(
        'zenith-experience-change',
        update
      )
    }
  }, [])

  return (
    <details
      ref={ref}
      className="guided-science zenith-advanced"
      open={open}
      onToggle={event => setOpen(event.currentTarget.open)}
    >
      <summary>
        <Atom size={21}/>

        <div>
          <strong>
            {title ?? (
              zh ? '探索科学原理' : 'Explore the science'
            )}
          </strong>

          <small>
            {zh
              ? '高级数学分析与技术记录'
              : 'Advanced measurements and technical records'}
          </small>
        </div>

        <ChevronDown
          size={19}
          className="advanced-chevron"
        />
      </summary>

      <div className="advanced-content">
        {children}
      </div>
    </details>
  )
}
