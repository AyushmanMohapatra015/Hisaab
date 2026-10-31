import { useState } from 'react'
import { landingStrings } from './strings'
import { useHeroNotebookScene } from './useHeroNotebookScene'
import './landing.css'

export function Landing() {
  const [exampleConfirmed, setExampleConfirmed] = useState<boolean>(false)
  const [liveMessage, setLiveMessage] = useState<string>('')

  const {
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
  } = useHeroNotebookScene()

  const handleConfirmExample = () => {
    setExampleConfirmed(true)
    setLiveMessage(landingStrings.example.liveAnnouncementSaved)
  }

  const handleResetExample = () => {
    setExampleConfirmed(false)
    setLiveMessage(landingStrings.example.liveAnnouncementDraft)
  }

  const showCoarseMotionToggle = pointerMode === 'coarse' && !reducedMotion && !videoFailed
  const showVideoLayer =
    shouldMountVideo && videoReady && (pointerMode === 'fine' || isCoarsePlaying)

  return (
    <div className="hl-page">
      <a className="hl-skip-link" href="#hl-hero-headline">
        {landingStrings.skipToContent}
      </a>

      <div className="hl-hero-shell">
        <header className="hl-header" data-no-scrub="true">
          <div className="hl-container hl-header-inner">
            <a
              className="hl-brand"
              href={landingStrings.brand.href}
              aria-label={landingStrings.brand.ariaLabel}
            >
              <span className="hl-brand-latin">{landingStrings.brand.latin}</span>
              <span className="hl-brand-divider" aria-hidden="true">
                /
              </span>
              <span className="hl-brand-hindi" lang="hi">
                {landingStrings.brand.hindi}
              </span>
            </a>

            <nav className="hl-nav" aria-label={landingStrings.nav.ariaLabel}>
              <a className="hl-nav-link" href={landingStrings.nav.howItWorksHref}>
                {landingStrings.nav.howItWorks}
              </a>
              <a className="hl-nav-link" href={landingStrings.nav.privacyHref}>
                {landingStrings.nav.privacy}
              </a>
              <a className="hl-nav-cta" href={landingStrings.nav.openAppHref}>
                {landingStrings.nav.openApp}
              </a>
            </nav>
          </div>
        </header>

        <section
          ref={heroRef}
          className="hl-hero"
          aria-labelledby="hl-hero-headline"
        >
          <div className="hl-hero-stage" aria-hidden="true">
            {!posterFailed && (
              <img
                className="hl-hero-poster"
                src={landingStrings.assets.posterPath}
                alt={landingStrings.hero.artworkAlt}
                 fetchPriority="high"
                decoding="async"
                onLoad={handlePosterLoad}
                onError={handlePosterError}
              />
            )}

            {shouldMountVideo && (
              <video
                ref={videoRef}
                className={`hl-hero-video ${showVideoLayer ? 'hl-hero-video--visible' : ''}`}
                src={landingStrings.assets.videoPath}
                poster={!posterFailed ? landingStrings.assets.posterPath : undefined}
                muted
                playsInline
                preload="metadata"
                aria-hidden="true"
                tabIndex={-1}
                onLoadedMetadata={handleVideoLoadedMetadata}
                onError={handleVideoError}
                onEnded={handleVideoEnded}
              />
            )}

            <div className="hl-hero-scrim" />
          </div>

          <div className="hl-container hl-hero-content-wrap">
            <div className="hl-hero-copy">
              <p className="hl-eyebrow">{landingStrings.hero.eyebrow}</p>
              <h1 id="hl-hero-headline" className="hl-hero-headline" lang="hi" tabIndex={-1}>
                {landingStrings.hero.headlineLines.map((line, index) => <span className="hl-headline-line" key={line}>{index > 0 ? ' ' : ''}{line}</span>)}
              </h1>
              <p className="hl-hero-supporting">{landingStrings.hero.supporting}</p>

              <div className="hl-hero-actions" data-no-scrub="true">
                <a className="hl-btn-primary" href={landingStrings.hero.primaryHref}>
                  {landingStrings.hero.primaryAction}
                </a>
                <a className="hl-link-secondary" href={landingStrings.hero.secondaryHref}>
                  {landingStrings.hero.secondaryAction}
                </a>
              </div>
            </div>

            <div className="hl-hero-meta" data-no-scrub="true">
              {showDesktopCue && (
                <p className="hl-pointer-cue">{landingStrings.hero.pointerCue}</p>
              )}

              {showCoarseMotionToggle && (
                <button
                  type="button"
                  className="hl-motion-toggle"
                  onClick={toggleCoarsePlayback}
                  aria-pressed={isCoarsePlaying}
                >
                  {isCoarsePlaying
                    ? landingStrings.hero.stopAnimation
                    : landingStrings.hero.playAnimation}
                </button>
              )}
            </div>
          </div>
        </section>
      </div>

      <main id="main-content" className="hl-main">
        <section
          id="how"
          className="hl-section hl-how-section"
          aria-labelledby="hl-how-heading"
        >
          <div className="hl-container">
            <div className="hl-editorial-grid">
              <div className="hl-steps-column">
                <h2 id="hl-how-heading" className="hl-section-eyebrow">
                  {landingStrings.how.eyebrow}
                </h2>

                <ol className="hl-steps-list">
                  {landingStrings.how.steps.map(step => {
                    const isStepActive =
                      (step.id === 'speak' && !exampleConfirmed) ||
                      (step.id === 'review' && !exampleConfirmed) ||
                      (step.id === 'confirm' && exampleConfirmed)

                    return (
                      <li
                        key={step.id}
                        className={`hl-step-item ${isStepActive ? 'hl-step-item--active' : ''}`}
                      >
                        <span className="hl-step-num" aria-hidden="true">
                          {step.numberLabel}
                        </span>
                        <div className="hl-step-body">
                          <h3 className="hl-step-title">{step.title}</h3>
                          <p className="hl-step-desc">{step.description}</p>
                        </div>
                      </li>
                    )
                  })}
                </ol>
              </div>

              <div
                id={landingStrings.example.id}
                className="hl-example-column"
                aria-labelledby="hl-example-heading"
              >
                <article
                  className={`hl-ledger-sheet ${
                    exampleConfirmed ? 'hl-ledger-sheet--saved' : 'hl-ledger-sheet--draft'
                  }`}
                >
                  <header className="hl-sheet-header">
                    <span id="hl-example-heading" className="hl-sheet-kicker">
                      {landingStrings.example.label}
                    </span>
                    <span
                      className={`hl-sheet-status ${
                        exampleConfirmed ? 'hl-sheet-status--saved' : 'hl-sheet-status--draft'
                      }`}
                    >
                      {exampleConfirmed
                        ? landingStrings.example.statusSaved
                        : landingStrings.example.statusDraft}
                    </span>
                  </header>

                  <ol className="hl-sheet-stepper" aria-label="Example progress">
                    <li className="hl-sheet-step hl-sheet-step--done">
                      <span>1. {landingStrings.example.stepLabels.speak}</span>
                    </li>
                    <li
                      className={`hl-sheet-step ${
                        !exampleConfirmed ? 'hl-sheet-step--current' : 'hl-sheet-step--done'
                      }`}
                    >
                      <span>2. {landingStrings.example.stepLabels.review}</span>
                    </li>
                    <li
                      className={`hl-sheet-step ${
                        exampleConfirmed ? 'hl-sheet-step--current hl-sheet-step--done' : ''
                      }`}
                    >
                      <span>3. {landingStrings.example.stepLabels.confirm}</span>
                    </li>
                  </ol>

                  <div className="hl-sheet-phrase-block">
                    <p className="hl-sheet-sublabel">{landingStrings.example.spokenLabel}</p>
                    <blockquote className="hl-sheet-quote" lang="hi">
                      “{landingStrings.example.phraseHi}”
                    </blockquote>
                  </div>

                  <div className="hl-sheet-review-block">
                    <div className="hl-sheet-employer-row">
                      <span className="hl-sheet-employer-name" lang="hi">
                        {landingStrings.example.employerValueHi}
                      </span>
                      <span className="hl-sheet-employer-meta">
                        {landingStrings.example.employerMeta}
                      </span>
                    </div>

                    <dl className="hl-sheet-amounts">
                      {landingStrings.example.amounts.map(row => (
                        <div
                          key={row.id}
                          className={`hl-sheet-amount-row ${
                            row.id === 'remaining' ? 'hl-sheet-amount-row--highlight' : ''
                          }`}
                        >
                          <dt className="hl-sheet-amount-label">{row.label}</dt>
                          <dd className="hl-sheet-amount-value">{row.value}</dd>
                        </div>
                      ))}
                    </dl>
                  </div>

                  <div className="hl-sheet-actions">
                    {!exampleConfirmed ? (
                      <button
                        type="button"
                        className="hl-btn-confirm"
                        onClick={handleConfirmExample}
                      >
                        {landingStrings.example.confirmButton}
                      </button>
                    ) : (
                      <div className="hl-sheet-saved-bar">
                        <span className="hl-saved-badge">
                          <svg
                            className="hl-check-icon"
                            viewBox="0 0 16 16"
                            aria-hidden="true"
                            focusable="false"
                          >
                            <path
                              d="M3.5 8.5L6.5 11.5L12.5 4.5"
                              fill="none"
                              stroke="currentColor"
                              strokeWidth="1.75"
                              strokeLinecap="round"
                              strokeLinejoin="round"
                            />
                          </svg>
                          {landingStrings.example.statusSaved}
                        </span>
                        <button
                          type="button"
                          className="hl-btn-reset"
                          onClick={handleResetExample}
                        >
                          {landingStrings.example.resetButton}
                        </button>
                      </div>
                    )}
                  </div>

                  <p className="hl-sheet-disclaimer">{landingStrings.example.disclaimer}</p>

                  <div className="hl-sr-only" aria-live="polite" aria-atomic="true">
                    {liveMessage}
                  </div>
                </article>
              </div>
            </div>
          </div>
        </section>

        <section
          id={landingStrings.trust.id}
          className="hl-section hl-trust-section"
          aria-labelledby="hl-trust-heading"
        >
          <div className="hl-container">
            <div className="hl-trust-layout">
              <h2 id="hl-trust-heading" className="hl-section-eyebrow">
                {landingStrings.trust.eyebrow}
              </h2>

              <div className="hl-trust-columns">
                <div className="hl-trust-item">
                  <h3 className="hl-trust-statement">{landingStrings.trust.confirmTitle}</h3>
                  <p className="hl-trust-detail">{landingStrings.trust.confirmBody}</p>
                </div>

                <div className="hl-trust-item">
                  <h3 className="hl-trust-statement">{landingStrings.trust.shareTitle}</h3>
                  <p className="hl-trust-detail">{landingStrings.trust.shareBody}</p>
                </div>
              </div>
            </div>
          </div>
        </section>
      </main>

      <footer className="hl-footer">
        <div className="hl-container hl-footer-inner">
          <div className="hl-footer-brand-group">
            <a className="hl-footer-brand" href={landingStrings.brand.href}>
              <span>{landingStrings.brand.latin}</span>
              <span className="hl-brand-divider" aria-hidden="true">
                /
              </span>
              <span lang="hi">{landingStrings.brand.hindi}</span>
            </a>
            <p className="hl-footer-note">{landingStrings.footer.note}</p>
          </div>

          <a className="hl-footer-link" href={landingStrings.footer.openAppHref}>
            {landingStrings.footer.openApp} →
          </a>
        </div>
      </footer>
    </div>
  )
}
