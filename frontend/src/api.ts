export const sessionExpiredEvent = 'hisaab-session-expired'

export class ApiError extends Error {
  status: number
  detail: string
  constructor(status: number, detail = `request_${status}`) {
    super(detail)
    this.status = status
    this.detail = detail
  }
}

const SAFE_FILENAME_RE = /^[A-Za-z0-9._-]+\.pdf$/

function parseDispositionFilename(header: string | null, fallback: string): string {
  const match = header?.match(/filename="?([^";\r\n]+)"?/i)
  const candidate = match?.[1]?.trim() ?? ''
  return SAFE_FILENAME_RE.test(candidate) ? candidate : fallback
}

export async function api<T>(path: string, options: RequestInit = {}): Promise<T> {
  const headers = new Headers(options.headers)
  const token = localStorage.getItem('hisaab-token')
  if (token) headers.set('Authorization', `Bearer ${token}`)
  if (options.body && !(options.body instanceof FormData)) headers.set('Content-Type', 'application/json')
  const response = await fetch(path, { ...options, headers, cache: 'no-store' })
  if (!response.ok) {
    // A late response from an older profile must never sign out a newer one.
    if (response.status === 401 && token && localStorage.getItem('hisaab-token') === token) {
      localStorage.removeItem('hisaab-token')
      window.dispatchEvent(new CustomEvent(sessionExpiredEvent, { detail: { token } }))
    }
    throw new Error(`request_${response.status}`)
  }
  return response.status === 204 ? undefined as T : response.json()
}

export async function apiStatementPdf(
  employerId: string,
  month: string,
  signal?: AbortSignal,
): Promise<{ blob: Blob; filename: string }> {
  const headers = new Headers()
  const token = localStorage.getItem('hisaab-token')
  if (token) headers.set('Authorization', `Bearer ${token}`)
  const params = new URLSearchParams({ employer_id: employerId, month })
  const response = await fetch(`/api/statement.pdf?${params.toString()}`, {
    method: 'GET',
    headers,
    cache: 'no-store',
    signal,
  })
  if (!response.ok) {
    if (response.status === 401 && token && localStorage.getItem('hisaab-token') === token) {
      localStorage.removeItem('hisaab-token')
      window.dispatchEvent(new CustomEvent(sessionExpiredEvent, { detail: { token } }))
    }
    let detail = `request_${response.status}`
    try {
      const body = (await response.json()) as { detail?: unknown }
      if (typeof body?.detail === 'string' && body.detail) detail = body.detail
    } catch {
      /* Non-JSON error body falls back to status code. */
    }
    throw new ApiError(response.status, detail)
  }
  const contentType = (response.headers.get('content-type') || '').toLowerCase()
  if (contentType.split(';')[0].trim() !== 'application/pdf') {
    throw new ApiError(503, 'invalid_pdf_content_type')
  }
  const bytes = new Uint8Array(await response.arrayBuffer())
  if (
    bytes.byteLength < 100 || bytes.byteLength > 4 * 1024 * 1024 ||
    bytes[0] !== 0x25 ||
    bytes[1] !== 0x50 ||
    bytes[2] !== 0x44 ||
    bytes[3] !== 0x46 ||
    bytes[4] !== 0x2d
  ) {
    throw new ApiError(503, 'invalid_pdf_signature')
  }
  const safeEmp = employerId.replace(/[^A-Za-z0-9_-]+/g, '').slice(0, 8) || 'emp'
  const fallback = `hisaab-statement-${month}-${safeEmp}.pdf`
  const filename = parseDispositionFilename(response.headers.get('content-disposition'), fallback)
  return { blob: new Blob([bytes], { type: 'application/pdf' }), filename }
}

export function mockAudio(): Blob {
  // Valid 0.5s WAV; the server maps the filename to an explicit scripted fixture.
  const buffer = new ArrayBuffer(44 + 16000)
  const view = new DataView(buffer)
  const str = (offset: number, text: string) => [...text].forEach((c, i) => view.setUint8(offset+i, c.charCodeAt(0)))
  str(0, 'RIFF'); view.setUint32(4, buffer.byteLength-8, true); str(8, 'WAVE'); str(12, 'fmt ')
  view.setUint32(16, 16, true); view.setUint16(20, 1, true); view.setUint16(22, 1, true)
  view.setUint32(24, 16000, true); view.setUint32(28, 32000, true); view.setUint16(32, 2, true)
  view.setUint16(34, 16, true); str(36, 'data'); view.setUint32(40, 16000, true)
  return new Blob([buffer], {type: 'audio/wav'})
}
