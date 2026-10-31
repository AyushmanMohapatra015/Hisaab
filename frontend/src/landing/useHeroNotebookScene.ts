import { useCallback, useEffect, useRef, useState, type RefObject } from 'react'

export type PointerMode = 'fine' | 'coarse'

export interface UseHeroNotebookSceneResult {
  heroRef: RefObject<HTMLElement | null>
  videoRef: RefObject<HTMLVideoElement | null>
  pointerMode: PointerMode
  reducedMotion: boolean
  posterFailed: boolean
  videoReady: boolean
  videoFailed: boolean
  shouldMountVideo: boolean
  isCoarsePlaying: boolean
  showDesktopCue: boolean
  handlePosterLoad: () => void
  handlePosterError: () => void
  handleVideoLoadedMetadata: () => void
  handleVideoError: () => void
  handleVideoEnded: () => void
  toggleCoarsePlayback: () => void
}

const RESTING_TIME_SECONDS = 0.25
const END_GUARD_SECONDS = 0.14
const DAMPING_FACTOR = 0.14
const CONVERGENCE_EPSILON = 0.018
const INTERACTIVE_SELECTOR = 'a, button, input, select, textarea, label, [role="button"], [data-no-scrub="true"]'

function clamp(value: number, min: number, max: number): number {
  return Math.min(Math.max(value, min), max)
}

export function useHeroNotebookScene(): UseHeroNotebookSceneResult {
  const heroRef = useRef<HTMLElement | null>(null)
  const videoRef = useRef<HTMLVideoElement | null>(null)

  const [pointerMode, setPointerMode] = useState<PointerMode>('coarse')
  const [reducedMotion, setReducedMotion] = useState<boolean>(false)
  const [posterLoaded, setPosterLoaded] = useState<boolean>(false)
  const [posterFailed, setPosterFailed] = useState<boolean>(false)
  const [videoRequested, setVideoRequested] = useState<boolean>(false)
  const [videoReady, setVideoReady] = useState<boolean>(false)
  const [videoFailed, setVideoFailed] = useState<boolean>(false)
  const [isCoarsePlaying, setIsCoarsePlaying] = useState<boolean>(false)
  const [heroVisible, setHeroVisible] = useState<boolean>(true)
  const [pageHidden, setPageHidden] = useState<boolean>(false)

  // Imperative refs for zero-rerender pointer scrubbing
  const durationRef = useRef<number>(0)
  const targetTimeRef = useRef<number>(RESTING_TIME_SECONDS)
  const smoothedTimeRef = useRef<number>(RESTING_TIME_SECONDS)
  const lastSeekTimeRef = useRef<number>(-1)
  const isSeekingRef = useRef<boolean>(false)
  const queuedSeekTimeRef = useRef<number | null>(null)
  const rafIdRef = useRef<number | null>(null)
  const pendingAutoPlayRef = useRef<boolean>(false)
  const seekWatchdogRef = useRef<number | null>(null)

  // Detect pointer precision and prefers-reduced-motion
  useEffect(() => {
    if (typeof window === 'undefined' || typeof window.matchMedia !== 'function') {
      return
    }

    const fineQuery = window.matchMedia('(min-width: 961px) and (hover: hover) and (pointer: fine)')
    const motionQuery = window.matchMedia('(prefers-reduced-motion: reduce)')

    const syncCapabilities = () => {
      const isFine = fineQuery.matches
      const isReduced = motionQuery.matches
      setPointerMode(isFine ? 'fine' : 'coarse')
      setReducedMotion(isReduced)
      if (isReduced) {
        setIsCoarsePlaying(false)
      }
    }

    syncCapabilities()

    fineQuery.addEventListener('change', syncCapabilities)
    motionQuery.addEventListener('change', syncCapabilities)
    return () => {
      fineQuery.removeEventListener('change', syncCapabilities)
      motionQuery.removeEventListener('change', syncCapabilities)
    }
  }, [])

  // Defer video bytes on fine-pointer desktop until poster settles (or short fallback timer)
  useEffect(() => {
    if (reducedMotion || videoFailed) {
      return
    }
    if (pointerMode === 'fine') {
      if (posterLoaded || posterFailed) {
        setVideoRequested(true)
        return
      }
      const timerId = window.setTimeout(() => {
        setVideoRequested(true)
      }, 450)
      return () => window.clearTimeout(timerId)
    }
  }, [pointerMode, reducedMotion, posterLoaded, posterFailed, videoFailed])

  // Track hero viewport visibility
  useEffect(() => {
    const node = heroRef.current
    if (!node || typeof IntersectionObserver === 'undefined') {
      return
    }
    const observer = new IntersectionObserver(
      entries => {
        const entry = entries[0]
        if (entry) {
          setHeroVisible(entry.isIntersecting)
        }
      },
      { threshold: 0.05 },
    )
    observer.observe(node)
    return () => observer.disconnect()
  }, [])

  // Track document visibility
  useEffect(() => {
    const onVisibilityChange = () => {
      const hidden = document.visibilityState === 'hidden'
      setPageHidden(hidden)
      if (hidden && videoRef.current && !videoRef.current.paused) {
        videoRef.current.pause()
        setIsCoarsePlaying(false)
      }
    }
    document.addEventListener('visibilitychange', onVisibilityChange)
    return () => document.removeEventListener('visibilitychange', onVisibilityChange)
  }, [])

  const clearSeekWatchdog = useCallback(() => {
    if (seekWatchdogRef.current !== null) {
      window.clearTimeout(seekWatchdogRef.current)
      seekWatchdogRef.current = null
    }
  }, [])

  const commitSeek = useCallback(
    (timeSeconds: number) => {
      const video = videoRef.current
      const duration = durationRef.current
      if (!video || !Number.isFinite(duration) || duration <= 0) {
        return
      }
      const maxSafeTime = Math.max(0.05, duration - END_GUARD_SECONDS)
      const bounded = clamp(timeSeconds, 0.05, maxSafeTime)

      if (Math.abs(bounded - lastSeekTimeRef.current) < 0.012) {
        return
      }

      if (isSeekingRef.current) {
        queuedSeekTimeRef.current = bounded
        return
      }

      try {
        isSeekingRef.current = true
        lastSeekTimeRef.current = bounded
        clearSeekWatchdog()
        // A stalled seek falls back to the poster rather than issuing more seeks.
        seekWatchdogRef.current = window.setTimeout(() => {
          isSeekingRef.current = false
          queuedSeekTimeRef.current = null
          setVideoFailed(true)
          setVideoReady(false)
        }, 3000)
        video.currentTime = bounded
      } catch {
        isSeekingRef.current = false
        clearSeekWatchdog()
      }
    },
    [clearSeekWatchdog],
  )

  // Attach serialized seeked listener to the video element
  useEffect(() => {
    const video = videoRef.current
    if (!video) {
      return
    }

    const onSeeked = () => {
      clearSeekWatchdog()
      isSeekingRef.current = false
      const nextTime = queuedSeekTimeRef.current
      if (nextTime !== null) {
        queuedSeekTimeRef.current = null
        commitSeek(nextTime)
      }
    }

    video.addEventListener('seeked', onSeeked)
    return () => {
      video.removeEventListener('seeked', onSeeked)
      clearSeekWatchdog()
      isSeekingRef.current = false
      queuedSeekTimeRef.current = null
    }
  }, [videoReady, commitSeek, clearSeekWatchdog])

  // Fine-pointer desktop cursor scrubbing (no React state updates on pointermove)
  useEffect(() => {
    const hero = heroRef.current
    if (
      !hero ||
      pointerMode !== 'fine' ||
      reducedMotion ||
      !videoReady ||
      videoFailed ||
      !heroVisible ||
      pageHidden
    ) {
      if (rafIdRef.current !== null) {
        window.cancelAnimationFrame(rafIdRef.current)
        rafIdRef.current = null
      }
      return
    }

    const stepLoop = () => {
      rafIdRef.current = null
      const diff = targetTimeRef.current - smoothedTimeRef.current
      if (Math.abs(diff) > CONVERGENCE_EPSILON) {
        smoothedTimeRef.current += diff * DAMPING_FACTOR
        commitSeek(smoothedTimeRef.current)
        rafIdRef.current = window.requestAnimationFrame(stepLoop)
      } else {
        smoothedTimeRef.current = targetTimeRef.current
        commitSeek(smoothedTimeRef.current)
      }
    }

    const ensureLoopRunning = () => {
      if (rafIdRef.current === null) {
        rafIdRef.current = window.requestAnimationFrame(stepLoop)
      }
    }

    const onPointerMove = (event: PointerEvent) => {
      if (event.pointerType && event.pointerType !== 'mouse' && event.pointerType !== 'pen') {
        return
      }
      // Do not scrub while user is selecting text or dragging with a button pressed
      if (event.buttons !== 0) {
        return
      }
      const selection = window.getSelection?.()
      if (selection && !selection.isCollapsed) {
        return
      }
      // Ignore interactive controls (links, buttons, header nav)
      const targetNode = event.target instanceof Element ? event.target : null
      if (targetNode && targetNode.closest(INTERACTIVE_SELECTOR)) {
        return
      }

      const duration = durationRef.current
      if (!Number.isFinite(duration) || duration <= 0) {
        return
      }

      const rect = hero.getBoundingClientRect()
      if (rect.width <= 0 || rect.height <= 0) {
        return
      }

      const normX = clamp((event.clientX - rect.left) / rect.width, 0, 1)
      const minTime = 0.08
      const maxTime = Math.max(minTime, duration - END_GUARD_SECONDS)
      targetTimeRef.current = minTime + normX * (maxTime - minTime)

      ensureLoopRunning()
    }

    const onPointerLeave = () => {
      // Hold current pose on leave instead of snapping back
      targetTimeRef.current = smoothedTimeRef.current
    }

    hero.addEventListener('pointermove', onPointerMove, { passive: true })
    hero.addEventListener('pointerleave', onPointerLeave, { passive: true })

    return () => {
      hero.removeEventListener('pointermove', onPointerMove)
      hero.removeEventListener('pointerleave', onPointerLeave)
      if (rafIdRef.current !== null) {
        window.cancelAnimationFrame(rafIdRef.current)
        rafIdRef.current = null
      }
    }
  }, [pointerMode, reducedMotion, videoReady, videoFailed, heroVisible, pageHidden, commitSeek])

  const handlePosterLoad = useCallback(() => {
    setPosterLoaded(true)
    setPosterFailed(false)
  }, [])

  const handlePosterError = useCallback(() => {
    setPosterFailed(true)
  }, [])

  const handleVideoLoadedMetadata = useCallback(() => {
    const video = videoRef.current
    if (!video) {
      return
    }
    const duration = video.duration
    if (!Number.isFinite(duration) || duration <= 0) {
      setVideoFailed(true)
      return
    }

    durationRef.current = duration
    const initialPose = Math.min(RESTING_TIME_SECONDS, Math.max(0.05, duration - END_GUARD_SECONDS))
    targetTimeRef.current = initialPose
    smoothedTimeRef.current = initialPose
    setVideoReady(true)
    setVideoFailed(false)

    if (pointerMode === 'fine' && !reducedMotion) {
      video.pause()
      commitSeek(initialPose)
    } else if (pendingAutoPlayRef.current && !reducedMotion) {
      pendingAutoPlayRef.current = false
      video
        .play()
        .then(() => {
          setIsCoarsePlaying(true)
        })
        .catch(() => {
          setIsCoarsePlaying(false)
        })
    }
  }, [pointerMode, reducedMotion, commitSeek])

  const handleVideoError = useCallback(() => {
    pendingAutoPlayRef.current = false
    setIsCoarsePlaying(false)
    setVideoReady(false)
    setVideoFailed(true)
  }, [])

  const handleVideoEnded = useCallback(() => {
    setIsCoarsePlaying(false)
  }, [])

  const toggleCoarsePlayback = useCallback(() => {
    if (reducedMotion || videoFailed) {
      return
    }
    if (!videoRequested) {
      pendingAutoPlayRef.current = true
      setVideoRequested(true)
      return
    }

    const video = videoRef.current
    if (!video) {
      return
    }

    if (isCoarsePlaying || !video.paused) {
      video.pause()
      setIsCoarsePlaying(false)
      return
    }

    if (video.ended || video.currentTime >= (durationRef.current || 0) - END_GUARD_SECONDS) {
      try {
        video.currentTime = 0
      } catch {
        // Ignore seek reset failure
      }
    }

    video
      .play()
      .then(() => {
        setIsCoarsePlaying(true)
      })
      .catch(() => {
        setIsCoarsePlaying(false)
      })
  }, [reducedMotion, videoFailed, videoRequested, isCoarsePlaying])

  const shouldMountVideo = !reducedMotion && !videoFailed && videoRequested
  const showDesktopCue = pointerMode === 'fine' && !reducedMotion && !videoFailed

  useEffect(() => {
    if (!heroVisible || pageHidden || reducedMotion) {
      pendingAutoPlayRef.current = false
      videoRef.current?.pause()
      setIsCoarsePlaying(false)
      queuedSeekTimeRef.current = null
      clearSeekWatchdog()
    }
  }, [heroVisible, pageHidden, reducedMotion, clearSeekWatchdog])

  useEffect(() => {
    if (!shouldMountVideo || videoReady) return
    const timer = window.setTimeout(handleVideoError, 10000)
    return () => window.clearTimeout(timer)
  }, [shouldMountVideo, videoReady, handleVideoError])

  return {
    heroRef,
    videoRef,
    pointerMode,
    reducedMotion,
    posterFailed,
    videoReady,
    videoFailed,
    shouldMountVideo,
    isCoarsePlaying,
    showDesktopCue,
    handlePosterLoad,
    handlePosterError,
    handleVideoLoadedMetadata,
    handleVideoError,
    handleVideoEnded,
    toggleCoarsePlayback,
  }
}
