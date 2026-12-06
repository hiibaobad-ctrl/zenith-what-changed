let scheduled = false

function correctContrast() {
  const root = document.querySelector('.v14-product')
  if (!root) return

  const elements = root.querySelectorAll<HTMLElement>(
    'div,section,article,aside,details,header,footer,main,td,th'
  )

  for (const el of elements) {
    if (el.hasAttribute('data-contrast-surface')) continue

    const style = getComputedStyle(el)
    const bg = style.backgroundColor

    const values = bg.match(/[\d.]+/g)?.map(Number)

    if (!values || values.length < 3) continue
    if (values.length === 4 && values[3] < 0.85) continue

    const [r,g,b] = values

    const brightness =
      0.2126 * r + 0.7152 * g + 0.0722 * b

    const saturation =
      Math.max(r,g,b) - Math.min(r,g,b)

    if (brightness > 205) {
      el.setAttribute('data-contrast-surface', 'light')
    } else if (
      brightness < 100 &&
      saturation > 20 &&
      el.style.background
    ) {
      el.setAttribute('data-contrast-surface', 'dark')
    }
  }
}

function scheduleContrast() {
  if (scheduled) return
  scheduled = true

  requestAnimationFrame(() => {
    scheduled = false
    correctContrast()
  })
}

export function installThemeContrast() {
  const observer = new MutationObserver(scheduleContrast)

  observer.observe(document.body, {
    childList: true,
    subtree: true
  })

  scheduleContrast()
}
