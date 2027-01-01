import { useState, useEffect } from 'react'

export function useSessionState<T>(
  key: string,
  initial: T
) {
  const [value, setValue] = useState<T>(() => {
    try {
      const saved = sessionStorage.getItem(key)
      return saved === null
        ? initial
        : JSON.parse(saved) as T
    } catch {
      return initial
    }
  })

  useEffect(() => {
    try {
      sessionStorage.setItem(
        key,
        JSON.stringify(value)
      )
    } catch (error) {
      console.warn(
        'Session persistence unavailable',
        error
      )
    }
  }, [key, value])

  return [value, setValue] as const
}
