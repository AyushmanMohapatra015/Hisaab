export const sessionExpiredEvent = 'hisaab-session-expired'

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
