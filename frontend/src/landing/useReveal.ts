import { useEffect, useRef } from 'react'

/**
 * Intersection-based section reveal.
 * Adds .l-reveal--visible when the element enters the viewport.
 * With reduced motion, the class is applied immediately.
 */
export function useReveal<T extends HTMLElement>() {
  const ref = useRef<T>(null)
  useEffect(() => {
    const el = ref.current
    if (!el) return
    const reduced = window.matchMedia('(prefers-reduced-motion: reduce)').matches
    if (reduced || typeof IntersectionObserver === 'undefined') {
      el.classList.add('l-reveal--visible')
      return
    }

    const observer = new IntersectionObserver(
      (entries) => {
        entries.forEach((entry) => {
          if (entry.isIntersecting) {
            el.classList.remove('l-reveal--hidden')
            el.classList.add('l-reveal--visible')
            observer.unobserve(el)
          }
        })
      },
      { threshold: 0.05, rootMargin: '0px 0px 50px 0px' }
    )

    // Only hide if genuinely below the initial viewport
    const rect = el.getBoundingClientRect()
    if (rect.top > window.innerHeight) {
      el.classList.add('l-reveal--hidden')
      observer.observe(el)
    } else {
      el.classList.add('l-reveal--visible')
    }
    return () => observer.disconnect()
  }, [])
  return ref
}
