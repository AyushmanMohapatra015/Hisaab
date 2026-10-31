/** Original inline icons. No remote scripts, icon font or animation runtime. */
import type {ReactNode} from 'react'
export type IconName = 'ledger' | 'settings' | 'download' | 'share' | 'play' | 'refresh' | 'file' | 'image' | 'spinner' | 'shield' | 'trash' | 'mic' | 'check' | 'work' | 'payment'
const shapes: Record<IconName, ReactNode> = {
  ledger:<><rect x="4" y="3" width="16" height="18" rx="2"/><path d="M8 3v18M11 8h5M11 12h5M11 16h3"/></>,
  settings:<><path d="m9 4 1-2h4l1 2 2 1 2 0 2 3-1 2v3l1 2-2 3h-2l-2 1-1 2h-4l-1-2-2-1H5l-2-3 1-2v-3L3 8l2-3h2Z"/><circle cx="12" cy="11.5" r="3"/></>,
  download:<><path className="icon-travel" d="M12 3v12m-5-5 5 5 5-5"/><path d="M4 16v4h16v-4"/></>,
  share:<><path className="icon-lift" d="M12 15V3m-4 4 4-4 4 4"/><path d="M5 11v9h14v-9"/></>,
  play:<><path className="icon-play" d="m9 6 9 6-9 6Z"/><path d="M4 5v14"/></>,
  refresh:<><path d="M20 10a8 8 0 1 0-2 8M20 4v6h-6"/></>,
  file:<><path d="M13 3H5v18h14V9ZM13 3v6h6M8 13h8M8 17h5"/></>,
  image:<><rect x="3" y="3" width="18" height="18" rx="2"/><circle cx="8" cy="8" r="1"/><path d="m3 17 5-5 4 4 4-6 5 7"/></>,
  spinner:<><circle cx="12" cy="12" r="8" opacity=".2"/><path d="M12 4a8 8 0 0 1 8 8"/></>,
  shield:<><path d="m12 3 8 3v6c0 5-8 9-8 9s-8-4-8-9V6Z"/><path d="m8 12 3 3 5-6"/></>,
  trash:<><path d="M4 6h16M9 6V3h6v3M6 6l1 15h10l1-15M10 10v7M14 10v7"/></>,
  mic:<><rect x="9" y="2" width="6" height="13" rx="3"/><path d="M5 10v2a7 7 0 0 0 14 0v-2M12 19v3M8 22h8"/></>,
  check:<path className="icon-checkmark" d="m5 12 4 4L19 6"/>,
  work:<><rect x="3" y="7" width="18" height="14" rx="2"/><path d="M8 7V3h8v4M3 12h18M10 12v3h4v-3"/></>,
  payment:<><rect x="3" y="5" width="18" height="14" rx="2"/><path d="M3 9h18M7 15h3M16 12v4m-2-2 2 2 2-2"/></>,
}
export function Icon({name}:{name:IconName}) {
  return <svg className={`ui-icon ui-icon--${name}`} viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.7" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true" focusable="false">{shapes[name]}</svg>
}
