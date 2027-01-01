import { useCallback, useEffect, useState } from 'react'

/**
 * Watches one element against the viewport and returns its latest IntersectionObserverEntry.
 * Attach `ref` to the element. A new `rootMargin` starts a new observer.
 */
export const useIntersection = <T extends Element>(rootMargin = '0px') => {
  const [element, setElement] = useState<T | null>(null)
  const [entry, setEntry] = useState<IntersectionObserverEntry | null>(null)
  const ref = useCallback((node: T | null) => setElement(node), [])

  useEffect(() => {
    if (!element || typeof IntersectionObserver === 'undefined') return
    const observer = new IntersectionObserver(([latest]) => setEntry(latest ?? null), {
      rootMargin,
    })
    observer.observe(element)
    return () => observer.disconnect()
  }, [element, rootMargin])

  return { ref, entry }
}

/** True once the element has scrolled up past the top edge (after rootMargin), not just below. */
export const isAbove = (entry: IntersectionObserverEntry | null): boolean =>
  entry !== null &&
  !entry.isIntersecting &&
  entry.boundingClientRect.top < (entry.rootBounds?.top ?? 0)
