/** Local-only raster export: authoritative server totals, fixed templates, no external assets. */
export type StatementSummary = {
  employer_name: string
  month: string
  generated_at_ist: string
  period_days_display: string
  opening_balance_inr: number
  period_earned_inr: number
  period_received_inr: number
  closing_balance_inr: number
}
export type SummaryStrings = {
  summaryTitle: string; summaryOpening: string; summaryClosing: string
  summaryNote: string; summaryGenerated: string
  earned: string; received: string; days: string; brand: string
}

export async function renderSummaryImage(data: StatementSummary, s: SummaryStrings): Promise<Blob> {
  const amounts = [data.opening_balance_inr, data.period_earned_inr, data.period_received_inr, data.closing_balance_inr]
  if (!amounts.every(Number.isSafeInteger) || !/^\d{4}-(0[1-9]|1[0-2])$/.test(data.month)
    || typeof data.employer_name !== 'string' || data.employer_name.length > 256
    || typeof data.generated_at_ist !== 'string' || data.generated_at_ist.length > 80
    || typeof data.period_days_display !== 'string' || data.period_days_display.length > 30) {
    throw new Error('invalid_summary')
  }
  await document.fonts.ready
  const canvas = document.createElement('canvas')
  canvas.width = 1200; canvas.height = 1400
  const ctx = canvas.getContext('2d')
  if (!ctx) throw new Error('canvas_unavailable')
  ctx.fillStyle = '#f6f2e9'; ctx.fillRect(0, 0, 1200, 1400)
  const text = (value: string, x: number, y: number, size: number, color = '#292721', maxWidth = 1040) => {
    ctx.fillStyle = color
    let fitted = size
    do { ctx.font = `${fitted}px system-ui, sans-serif`; if (ctx.measureText(value).width <= maxWidth) break; fitted -= 1 } while (fitted >= 10)
    if (ctx.measureText(value).width > maxWidth) throw new Error('summary_text_too_long')
    ctx.fillText(value, x, y)
  }
  const money = (n: number) => new Intl.NumberFormat('en-IN', {style:'currency', currency:'INR', maximumFractionDigits:0}).format(n)
  ctx.fillStyle = '#a75237'; ctx.fillRect(80, 74, 64, 8)
  text(s.brand, 80, 156, 46)
  text(s.summaryTitle, 80, 236, 40)
  text(data.employer_name, 80, 318, 52)
  text(data.month, 80, 380, 30, '#665e54')
  const rows = [
    [s.summaryOpening, money(data.opening_balance_inr)],
    [s.earned, money(data.period_earned_inr)],
    [s.received, money(data.period_received_inr)],
    [s.days, data.period_days_display],
  ]
  rows.forEach(([label, value], i) => {
    const y = 490 + i * 110
    text(label, 80, y, 29, '#665e54', 600)
    ctx.textAlign = 'right'; text(value, 1120, y, 39, '#292721', 420); ctx.textAlign = 'left'
    ctx.fillStyle = '#ddd5c7'; ctx.fillRect(80, y + 27, 1040, 1)
  })
  text(s.summaryClosing, 80, 1000, 32)
  text(money(data.closing_balance_inr), 80, 1090, 76, '#a75237')
  text(`${s.summaryGenerated} ${data.generated_at_ist.slice(0, 16).replace('T', ' ')}`, 80, 1225, 23, '#665e54')
  text(s.summaryNote, 80, 1300, 24, '#665e54')
  return new Promise((resolve, reject) => canvas.toBlob(blob => {
    if (blob && blob.type === 'image/png' && blob.size <= 4 * 1024 * 1024) resolve(blob)
    else reject(new Error('image_export_failed'))
  }, 'image/png'))
}
