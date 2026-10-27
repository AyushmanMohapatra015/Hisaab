import { useEffect, useRef, useState, useCallback } from 'react'
import { landing as t } from './strings'

/**
 * LedgerHero — the purposeful 3D ledger object.
 *
 * Stages: 0=speaking → 1=fields settle → 2=confirmation → 3=saved
 * Advances to a real confirmation choice, then waits for the visitor.
 * Reduced motion shows the completed static state immediately.
 */
export function LedgerHero() {
  const [stage, setStage] = useState(0)
  const [autoPlaying, setAutoPlaying] = useState(true)
  const [visible, setVisible] = useState(true)
  const [pageVisible, setPageVisible] = useState(!document.hidden)
  const [reducedMotion, setReducedMotion] = useState(false)
  const [rejected, setRejected] = useState(false)
  const objectRef = useRef<HTMLDivElement>(null)
  const timerRef = useRef<ReturnType<typeof setTimeout> | null>(null)

  useEffect(() => {
    const mq = window.matchMedia('(prefers-reduced-motion: reduce)')
    setReducedMotion(mq.matches)
    if (mq.matches) {
      // Show final state immediately
      setStage(3)
      setAutoPlaying(false)
    }
    const handler = (e: MediaQueryListEvent) => {
      setReducedMotion(e.matches)
      if (e.matches) { setStage(3); setAutoPlaying(false) }
    }
    mq.addEventListener('change', handler)
    return () => mq.removeEventListener('change', handler)
  }, [])

  const clearTimer = useCallback(() => {
    if (timerRef.current) { clearTimeout(timerRef.current); timerRef.current = null }
  }, [])

  // Auto-advance sequence
  useEffect(() => {
    if (!autoPlaying || reducedMotion || !visible || !pageVisible) return
    clearTimer()
    if (stage < 2) {
      timerRef.current = setTimeout(() => {
        setStage(s => s + 1)
      }, 1200)
    }
    return clearTimer
  }, [stage, autoPlaying, reducedMotion, visible, pageVisible, clearTimer])

  // Manual advance / replay
  const advance = useCallback(() => {
    setRejected(false)
    if (stage < 3) {
      setAutoPlaying(false)
      setStage(s => s + 1)
    } else {
      setStage(reducedMotion ? 2 : 0)
      setAutoPlaying(!reducedMotion)
    }
  }, [stage, reducedMotion])

  const reject = () => {
    setAutoPlaying(false)
    setStage(0)
    setRejected(true)
  }

  // Pointer tilt (fine pointer only, never moves CTA)
  useEffect(() => {
    const el = objectRef.current
    if (!el) return
    const mq = window.matchMedia('(pointer: fine)')
    if (!mq.matches || reducedMotion || !visible || !pageVisible) return

    const handleMove = (e: PointerEvent) => {
      const rect = el.getBoundingClientRect()
      const x = (e.clientX - rect.left) / rect.width - 0.5
      const y = (e.clientY - rect.top) / rect.height - 0.5
      el.style.transform = `rotateY(${-8 + x * 6}deg) rotateX(${4 - y * 4}deg)`
    }
    const handleLeave = () => {
      el.style.transform = 'rotateY(-8deg) rotateX(4deg)'
    }
    const parent = el.parentElement
    parent?.addEventListener('pointermove', handleMove as EventListener)
    parent?.addEventListener('pointerleave', handleLeave as EventListener)
    return () => {
      parent?.removeEventListener('pointermove', handleMove as EventListener)
      parent?.removeEventListener('pointerleave', handleLeave as EventListener)
    }
  }, [reducedMotion, visible, pageVisible])

  // Pause when offscreen
  useEffect(() => {
    const el = objectRef.current
    if (!el || typeof IntersectionObserver === 'undefined') return
    const observer = new IntersectionObserver(([entry]) => {
      setVisible(entry.isIntersecting)
    }, { threshold: 0.1 })
    observer.observe(el)
    return () => observer.disconnect()
  }, [])

  useEffect(() => {
    const updateVisibility = () => setPageVisible(!document.hidden)
    document.addEventListener('visibilitychange', updateVisibility)
    return () => document.removeEventListener('visibilitychange', updateVisibility)
  }, [])

  const waveBarHeights = [14, 20, 10, 22, 16, 24, 12, 18]

  return (
    <div className="ledger-scene" aria-label={t.exampleLabel} data-paused={!visible || !pageVisible} data-playing={autoPlaying && visible && pageVisible}>
      <div className="ledger-object" ref={objectRef} data-stage={stage}>
        <span className="ledger-label">{t.exampleLabel}</span>

        {/* Depth layers */}
        <div className="ledger-layer-deep" aria-hidden="true" />
        <div className="ledger-layer-back" aria-hidden="true" />
        <div className="ledger-shadow" aria-hidden="true" />

        {/* Main paper */}
        <div className="ledger-paper" lang="hi">
          <div className="ledger-header">
            <div className="ledger-header__icon" aria-hidden="true">▤</div>
            <span className="ledger-header__title">हिसाब</span>
            <span className="ledger-header__date">आज</span>
          </div>

          {/* Waveform area */}
          <div className="ledger-wave" aria-hidden="true">
            <div className="ledger-wave__bars">
              {waveBarHeights.map((h, i) => (
                <div key={i} className="ledger-wave__bar" style={{ height: `${h}px` }} />
              ))}
            </div>
            <span className="ledger-wave__text">
              {t.exampleSpoken}
            </span>
          </div>

          {/* Wage rows */}
          <div className="ledger-rows" aria-hidden={stage === 0}>
            <div className="ledger-row">
              <span className="ledger-row__label">{t.exampleWork} · {t.exampleEmployer}</span>
              <span className="ledger-row__value">{t.exampleRate}/दिन</span>
            </div>
            <div className="ledger-row">
              <span className="ledger-row__label">पैसे मिले</span>
              <span className="ledger-row__value">{t.exampleReceived}</span>
            </div>
            <div className="ledger-row ledger-row--total">
              <span>बाकी</span>
              <span className="ledger-row__value">{t.exampleBalance}</span>
            </div>
          </div>

          {/* Confirmation buttons */}
          <div className="ledger-confirm" aria-hidden={stage !== 2}>
            <button
              className="ledger-confirm__btn ledger-confirm__btn--yes"
              onClick={advance}
              aria-label={t.exampleConfirm}
              disabled={stage !== 2}
            >
              {t.exampleConfirm}
            </button>
            <button
              className="ledger-confirm__btn ledger-confirm__btn--no"
              onClick={reject}
              disabled={stage !== 2}
            >
              {t.exampleReject}
            </button>
          </div>

          {/* Saved indicator */}
          {stage === 3 && <div className="ledger-saved" role="status">
            <span aria-hidden="true">✓</span>
            {t.exampleSaved}
          </div>}
        </div>
      </div>

      {/* Replay/advance control */}
      <div className="ledger-actions">
        <button
          className="l-btn-secondary ledger-replay"
          onClick={advance}
          aria-label={stage >= 3 ? (reducedMotion ? t.exampleReview : t.exampleReplay) : stage === 2 ? t.exampleConfirmAction : t.exampleNext}
        >
          {stage >= 3 ? `↻ ${reducedMotion ? t.exampleReview : t.exampleReplay}` : `→ ${stage === 2 ? t.exampleConfirmAction : t.exampleNext}`}
        </button>
      </div>
      {rejected && <p className="ledger-example-status" role="status">{t.exampleRejected}</p>}
    </div>
  )
}
