/** Retire only Hisaab's former root-scoped worker after the /app/ migration. */
export async function retireLegacyWorker() {
  if (!('serviceWorker' in navigator)) return
  const rootScope = new URL('/', window.location.href).href
  const hisaabScript = new URL('/sw.js', window.location.href).href
  try {
    const registrations = await navigator.serviceWorker.getRegistrations()
    await Promise.all(registrations.filter(registration =>
      registration.scope === rootScope &&
      [registration.active, registration.waiting, registration.installing]
        .some(worker => worker?.scriptURL === hisaabScript)
    ).map(registration => registration.unregister()))
  } catch {
    // Storage/worker restrictions must not block either page from opening.
  }
}
