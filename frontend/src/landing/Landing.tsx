import { useRef, useState } from 'react'
import { LedgerHero } from './LedgerHero'
import { useReveal } from './useReveal'
import { landing as t } from './strings'
import './landing.css'

/** Trust section SVG icons — coherent single-stroke style */
function IconConfirm() {
  return (
    <svg width="20" height="20" viewBox="0 0 20 20" fill="none" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round">
      <path d="M4 10.5l4 4 8-9" />
    </svg>
  )
}
function IconLock() {
  return (
    <svg width="20" height="20" viewBox="0 0 20 20" fill="none" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round">
      <rect x="4" y="9" width="12" height="8" rx="2" />
      <path d="M7 9V6a3 3 0 0 1 6 0v3" />
    </svg>
  )
}
function IconEye() {
  return (
    <svg width="20" height="20" viewBox="0 0 20 20" fill="none" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round">
      <path d="M2 10s3-5 8-5 8 5 8 5-3 5-8 5-8-5-8-5z" />
      <circle cx="10" cy="10" r="2.5" />
    </svg>
  )
}

export function Landing() {
  const howRef = useReveal<HTMLElement>()
  const trustRef = useReveal<HTMLElement>()
  const exampleRef = useRef<HTMLDivElement>(null)
  const [exampleVersion, setExampleVersion] = useState(0)

  const scrollToExample = () => {
    setExampleVersion(version => version + 1)
    const reduced = window.matchMedia('(prefers-reduced-motion: reduce)').matches
    exampleRef.current?.scrollIntoView({ behavior: reduced ? 'instant' : 'smooth', block: 'center' })
  }

  return (
    <>
      {/* Skip link */}
      <a className="l-skip" href="#hero-content">Skip to content</a>

      {/* ── Nav ── */}
      <nav className="l-nav" aria-label="Main navigation">
        <div className="l-nav__inner">
          <a className="l-nav__brand" href="/" aria-label={`${t.navBrand} – ${t.navBrandSub}`}>
            <span className="l-nav__brand-icon" aria-hidden="true">▤</span>
            {t.navBrand}
            <small>{t.navBrandSub}</small>
          </a>
          <div className="l-nav__links">
            <a className="l-nav__link" href="#how">{t.navHow}</a>
            <a className="l-nav__link" href="#trust">{t.navPrivacy}</a>
            <a className="l-nav__cta" href="/app/">{t.navOpen} →</a>
          </div>
        </div>
      </nav>

      {/* ── Hero ── */}
      <section className="l-hero" id="hero-content" aria-labelledby="hero-heading">
        <div className="l-hero__inner">
          <div className="l-hero__copy">
            <h1 className="l-hero__headline" id="hero-heading" lang="hi">{t.headline}</h1>
            <p className="l-hero__subline">{t.subline}</p>
            <div className="l-hero__actions">
              <a className="l-btn-primary" href="/app/">{t.ctaPrimary} →</a>
              <button className="l-btn-secondary" onClick={scrollToExample}>{t.ctaSecondary}</button>
            </div>
          </div>
          <div ref={exampleRef}>
            <LedgerHero key={exampleVersion} />
          </div>
        </div>
      </section>

      {/* ── How it works ── */}
      <section className="l-how l-reveal" ref={howRef} id="how" aria-labelledby="how-heading">
        <div className="l-wrap">
          <h2 className="l-how__title" id="how-heading">{t.howTitle}</h2>
          <div className="l-steps" role="list">
            <div className="l-step" role="listitem">
              <div className="l-step__num" aria-hidden="true">1</div>
              <div className="l-step__content">
                <h3 className="l-step__label">{t.step1Label}</h3>
                <p className="l-step__text">{t.step1Text}</p>
              </div>
            </div>
            <div className="l-step" role="listitem">
              <div className="l-step__num" aria-hidden="true">2</div>
              <div className="l-step__content">
                <h3 className="l-step__label">{t.step2Label}</h3>
                <p className="l-step__text">{t.step2Text}</p>
              </div>
            </div>
            <div className="l-step" role="listitem">
              <div className="l-step__num" aria-hidden="true">3</div>
              <div className="l-step__content">
                <h3 className="l-step__label">{t.step3Label}</h3>
                <p className="l-step__text">{t.step3Text}</p>
              </div>
            </div>
          </div>
        </div>
      </section>

      {/* ── Trust ── */}
      <section className="l-trust l-reveal" ref={trustRef} id="trust" aria-labelledby="trust-heading">
        <div className="l-wrap">
          <h2 className="l-trust__title" id="trust-heading">{t.trustTitle}</h2>
          <div className="l-trust__grid">
            <div className="l-trust__item">
              <div className="l-trust__icon" aria-hidden="true"><IconConfirm /></div>
              <h3 className="l-trust__item-title">{t.trust1Title}</h3>
              <p className="l-trust__item-text">{t.trust1Text}</p>
            </div>
            <div className="l-trust__item">
              <div className="l-trust__icon" aria-hidden="true"><IconLock /></div>
              <h3 className="l-trust__item-title">{t.trust2Title}</h3>
              <p className="l-trust__item-text">{t.trust2Text}</p>
            </div>
            <div className="l-trust__item">
              <div className="l-trust__icon" aria-hidden="true"><IconEye /></div>
              <h3 className="l-trust__item-title">{t.trust3Title}</h3>
              <p className="l-trust__item-text">{t.trust3Text}</p>
            </div>
          </div>
          <p className="l-trust__note">{t.trustNote}</p>
        </div>
      </section>

      {/* ── Footer / CTA ── */}
      <footer className="l-footer">
        <div className="l-wrap">
          <a className="l-footer__cta" href="/app/">{t.footerCta} →</a>
          <p className="l-footer__note">{t.footerNote}</p>
          <p className="l-footer__attr">{t.footerAttr}</p>
        </div>
      </footer>
    </>
  )
}
