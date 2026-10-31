export interface LandingStepItem {
  readonly id: 'speak' | 'review' | 'confirm'
  readonly numberLabel: string
  readonly title: string
  readonly description: string
}

export interface ReviewAmountRow {
  readonly id: 'earned' | 'received' | 'remaining'
  readonly label: string
  readonly value: string
}

export const landingStrings = {
  skipToContent: 'Skip to content',
  brand: {
    latin: 'Hisaab',
    hindi: 'हिसाब',
    href: '/',
    ariaLabel: 'Hisaab home',
  },
  nav: {
    ariaLabel: 'Primary navigation',
    howItWorks: 'How it works',
    howItWorksHref: '#how',
    privacy: 'Privacy',
    privacyHref: '#trust',
    openApp: 'Open Hisaab',
    openAppHref: '/app/',
  },
  assets: {
    posterPath: '/landing/hero-poster.webp',
    videoPath: '/landing/hero-motion.mp4',
  },
  hero: {
    eyebrow: 'A Hindi voice wage ledger',
    headlineHi: 'बोल दो, हिसाब पक्का।',
    headlineLines: ['बोल दो,', 'हिसाब पक्का।'],
    supporting: 'Record work and payments in Hindi. Review every entry before saving.',
    primaryAction: 'Open Hisaab',
    primaryHref: '/app/',
    secondaryAction: 'See an example',
    secondaryHref: '#example',
    pointerCue: 'Move your pointer to turn',
    playAnimation: 'Play animation',
    stopAnimation: 'Stop animation',
    artworkAlt: 'Terracotta pocket notebook with two small inset eyes, charcoal spine, and ivory paper edges',
  },
  how: {
    eyebrow: 'How it works',
    steps: [
      {
        id: 'speak',
        numberLabel: '01',
        title: 'Speak',
        description: 'Say the day’s work and any payment received in Hindi.',
      },
      {
        id: 'review',
        numberLabel: '02',
        title: 'Review',
        description: 'Check the employer, date, and rupee amounts read back to you.',
      },
      {
        id: 'confirm',
        numberLabel: '03',
        title: 'Confirm',
        description: 'Approve the draft before it is written to your ledger.',
      },
    ] as const satisfies readonly LandingStepItem[],
  },
  example: {
    id: 'example',
    label: 'Illustrative example',
    spokenLabel: 'Spoken in Hindi',
    phraseHi: 'आज शर्मा जी के यहाँ काम किया, पाँच सौ दिहाड़ी, दो सौ मिले।',
    employerValueHi: 'शर्मा जी',
    employerMeta: 'Employer · Today',
    stepLabels: {
      speak: 'Speak',
      review: 'Review',
      confirm: 'Confirm',
    },
    amounts: [
      { id: 'earned', label: 'Earned', value: '₹500' },
      { id: 'received', label: 'Received', value: '₹200' },
      { id: 'remaining', label: 'Remaining', value: '₹300' },
    ] as const satisfies readonly ReviewAmountRow[],
    statusDraft: 'Draft · not saved',
    statusSaved: 'Example confirmed',
    confirmButton: 'Confirm example entry',
    resetButton: 'Reset example',
    disclaimer: 'Example only — no account data is changed.',
    liveAnnouncementDraft: 'Illustrative example reset to draft. Waiting for confirmation.',
    liveAnnouncementSaved: 'Illustrative example confirmed. ₹500 earned, ₹200 received, ₹300 remaining.',
  },
  trust: {
    id: 'trust',
    eyebrow: 'Privacy & control',
    confirmTitle: 'Entries require your confirmation.',
    confirmBody: 'Spoken details stay a draft until you check the numbers and confirm.',
    shareTitle: 'Sharing is your choice.',
    shareBody: 'Download a Hindi statement when you need one. You decide who receives it.',
  },
  footer: {
    note: 'A supporting personal record, not an official legal document.',
    openApp: 'Open Hisaab',
    openAppHref: '/app/',
  },
} as const
