import { useEffect, useRef, useState } from 'react'
import { ApiError, api, apiStatementPdf, mockAudio, sessionExpiredEvent } from '../api'
import { hi as hindi } from '../strings.hi'
import { en } from '../strings.en'
import { EnglishReview, OperationFields, displayDate, type ReviewTurn } from '../review.en'
import { renderSummaryImage, type StatementSummary } from '../statement-image'
import { Keypad, type KeypadField } from './Keypad'
import { Icon } from './Icon'
import './style.css'

type Employer = {id: string; name: string; balance_inr: number; days_total: number; earned: number; received: number}
type Turn = ReviewTurn & {reply_audio_url?: string; batch_id?: string; utterance_id?: string; retry_allowed: boolean; audio_unavailable?: boolean; keypad?: {field: KeypadField; revision: string}}
type Entry = {id: string; kind: string; work_date: string; amount_inr: number; status: string; audio_url?: string; keypad_inputs?: {field: KeypadField; value_inr: number}[]}
type Health = {mock: boolean; confirm_by_voice: boolean}
const money = (n: number) => new Intl.NumberFormat('hi-IN', {style: 'currency', currency: 'INR', maximumFractionDigits: 0}).format(n)
type Session = { token: string | null; controller: AbortController }
type PreparedStatement = {
  format: 'pdf' | 'png'
  employerId: string
  month: string
  filename: string
  url: string
  file: File | null
  canShare: boolean
}
const MONTH_PATTERN = /^\d{4}-(0[1-9]|1[0-2])$/
function currentIstMonth(): string {
  const parts = new Intl.DateTimeFormat('en-CA', {
    timeZone: 'Asia/Kolkata',
    year: 'numeric',
    month: '2-digit',
  }).formatToParts(new Date())
  const year = parts.find(p => p.type === 'year')?.value ?? '2026'
  const month = parts.find(p => p.type === 'month')?.value ?? '10'
  const candidate = `${year}-${month}`
  return MONTH_PATTERN.test(candidate) ? candidate : '2026-10'
}
const cancelled = () => new DOMException('Session changed', 'AbortError')
const isCancelled = (error: unknown) => error instanceof DOMException && error.name === 'AbortError'

export function App() {
  const [language, setLanguage] = useState<'hi'|'en'>(() => localStorage.getItem('hisaab-ui-language') === 'hi' ? 'hi' : 'en')
  const hi = language === 'en' ? en : hindi
  const displayText = (value: string) => {
    const key = (Object.keys(hindi) as (keyof typeof hindi)[]).find(key => hindi[key] === value || en[key] === value)
    return key ? hi[key] : value
  }
  useEffect(() => {
    document.documentElement.lang = language
    try {localStorage.setItem('hisaab-ui-language',language)} catch { /* Selection still works without storage. */ }
  }, [language])
  const replyPanel = useRef<HTMLElement | null>(null)
  const [profileToken, setProfileToken] = useState(localStorage.getItem('hisaab-token'))
  const started = Boolean(profileToken)
  const [health, setHealth] = useState<Health | null>(null)
  const [employers, setEmployers] = useState<Employer[]>([])
  const [turn, setTurn] = useState<Turn | null>(null)
  useEffect(() => {
    if (!turn || !window.matchMedia('(max-width: 760px)').matches) return
    const frame = requestAnimationFrame(() => replyPanel.current?.scrollIntoView({block:'start', behavior:'auto'}))
    return () => cancelAnimationFrame(frame)
  }, [turn?.utterance_id, turn?.batch_id, turn?.state, turn?.reply_text])
  const [keypadOpen, setKeypadOpen] = useState(false)
  const [keypadPending, setKeypadPending] = useState(false)
  const keypadOperation = useRef<{controller: AbortController; revision: string} | null>(null)
  const turnRef = useRef<Turn | null>(null)
  turnRef.current = turn
  const keypadButton = useRef<HTMLButtonElement>(null)
  const [status, setStatus] = useState<'idle'|'listening'|'uploading'|'speaking'>('idle')
  const [confirmPending, setConfirmPending] = useState(false)
  const [error, setError] = useState('')
  const [code, setCode] = useState('')
  const [screen, setScreen] = useState<'home'|'settings'|'ledger'>('home')
  const screenRef = useRef(screen)
  screenRef.current = screen
  const [selected, setSelected] = useState<Employer | null>(null)
  const [entries, setEntries] = useState<Entry[]>([])
  const [deleting, setDeleting] = useState(false)
  const [purging, setPurging] = useState(false)
  const deleteTrigger = useRef<HTMLButtonElement | null>(null)
  const deleteCancel = useRef<HTMLButtonElement | null>(null)
  useEffect(() => {
    if (deleting) deleteCancel.current?.focus()
  }, [deleting])
  function cancelDeletion() {
    if (purging) return
    setDeleting(false)
    deleteTrigger.current?.focus()
  }
  const [seconds, setSeconds] = useState(0)
  const [integrity, setIntegrity] = useState('')
  const [statementMonth, setStatementMonth] = useState<string>(() => currentIstMonth())
  const [statementLoading, setStatementLoading] = useState(false)
  const [preparingFormat, setPreparingFormat] = useState<'pdf' | 'png' | null>(null)
  const [statementError, setStatementError] = useState('')
  const [preparedStatement, setPreparedStatement] = useState<PreparedStatement | null>(null)
  const audio = useRef<HTMLAudioElement>(null)
  const micButton = useRef<HTMLButtonElement>(null)
  const recorder = useRef<MediaRecorder | null>(null)
  const stream = useRef<MediaStream | null>(null)
  const timer = useRef<ReturnType<typeof setInterval> | null>(null)
  const analyser = useRef<AudioContext | null>(null)
  const confirmation = useRef(false)
  const mounted = useRef(false)
  const captureVersion = useRef(0)
  const requestingMic = useRef(false)
  const session = useRef<Session>({token: profileToken, controller: new AbortController()})
  const statementController = useRef<AbortController | null>(null)
  const statementSeq = useRef(0)
  const sharingStatement = useRef(false)
  const statementUrl = useRef<string | null>(null)
  const selectedRef = useRef<Employer | null>(null)
  const ledgerVoidEmployer = useRef<string | null>(null)
  const monthRef = useRef<string>(statementMonth)
  selectedRef.current = selected
  monthRef.current = statementMonth

  function current(context: Session) {
    return mounted.current && context === session.current && !context.controller.signal.aborted
      && context.token === localStorage.getItem('hisaab-token')
  }
  function clearKeypad() {
    keypadOperation.current?.controller.abort()
    keypadOperation.current = null
    if (mounted.current) { setKeypadOpen(false); setKeypadPending(false) }
  }
  useEffect(() => {
    clearKeypad()
    setTurn(t => t ? {...t, keypad: undefined} : t)
  }, [screen])
  function revokeStatementUrl() {
    if (statementUrl.current) {
      URL.revokeObjectURL(statementUrl.current)
      statementUrl.current = null
    }
  }
  function clearStatement() {
    statementSeq.current += 1
    if (statementController.current) {
      statementController.current.abort()
      statementController.current = null
    }
    revokeStatementUrl()
    if (mounted.current) {
      setStatementLoading(false)
      setPreparingFormat(null)
      setStatementError('')
      setPreparedStatement(null)
    }
  }
  function cancelMedia() {
    paintMicLevel(0)
    captureVersion.current += 1
    requestingMic.current = false
    confirmation.current = false
    if (timer.current) clearInterval(timer.current)
    timer.current = null
    const mic = recorder.current
    recorder.current = null
    if (mic) {
      mic.onstop = null
      mic.ondataavailable = null
      mic.onerror = null
      if (mic.state === 'recording') mic.stop()
    }
    stream.current?.getTracks().forEach(track => track.stop())
    stream.current = null
    void analyser.current?.close().catch(() => {})
    analyser.current = null
    if (audio.current) {
      audio.current.pause()
      audio.current.removeAttribute('src')
      audio.current.load()
    }
  }
  function renewSession(token: string | null) {
    session.current.controller.abort()
    session.current = {token, controller: new AbortController()}
    return session.current
  }
  function resetSession(token: string | null, message = '') {
    setConfirmPending(false)
    ledgerVoidEmployer.current = null
    renewSession(token)
    clearKeypad()
    cancelMedia()
    clearStatement()
    setProfileToken(token)
    setEmployers([]); setTurn(null); setSelected(null); setEntries([])
    setScreen('home'); setDeleting(false); setPurging(false); setIntegrity('')
    setCode(''); setSeconds(0); setStatus('idle'); setError(message)
  }
  async function request<T>(path: string, options: RequestInit = {}, context = session.current): Promise<T> {
    if (!context.token || !current(context)) throw cancelled()
    try {
      const value = await api<T>(path, {...options, signal: context.controller.signal})
      if (!current(context)) throw cancelled()
      return value
    } catch (error) {
      if (!current(context)) throw cancelled()
      throw error
    }
  }

  const fail = (message: string = hi.error) => { setError(message); setStatus('idle'); navigator.vibrate?.([80, 50, 80]) }
  const failed = (error: unknown, message: string = hi.error) => { if (!isCancelled(error)) fail(message) }
  async function refresh(context = session.current) {
    const value = await request<Employer[]>('/api/employers', {}, context)
    if (current(context)) setEmployers(value)
  }
  useEffect(() => {
    mounted.current = true
    if (session.current.controller.signal.aborted) renewSession(localStorage.getItem('hisaab-token'))
    const expired = (event: Event) => {
      const token = (event as CustomEvent<{token: string}>).detail?.token
      if (token === session.current.token && !localStorage.getItem('hisaab-token')) {
        resetSession(null, hi.sessionExpired)
      }
    }
    const changed = (event: StorageEvent) => {
      if ((event.key === 'hisaab-token' || event.key === null)
        && localStorage.getItem('hisaab-token') !== session.current.token) {
        const token = localStorage.getItem('hisaab-token')
        resetSession(token, token ? '' : hi.sessionExpired)
      }
    }
    window.addEventListener(sessionExpiredEvent, expired)
    window.addEventListener('storage', changed)
    return () => {
      mounted.current = false
      session.current.controller.abort()
      clearKeypad()
      cancelMedia()
      clearStatement()
      window.removeEventListener(sessionExpiredEvent, expired)
      window.removeEventListener('storage', changed)
    }
  }, [])
  useEffect(() => {
    const context = session.current
    api<Health>('/api/health').then(value => { if (current(context)) setHealth(value) }).catch(error => { if (current(context)) failed(error) })
    if (profileToken) void refresh().catch(failed)
  }, [profileToken])

  async function receive(result: Turn, context = session.current, voidEmployerId: string | null = null) {
    if (!current(context)) return
    ledgerVoidEmployer.current = result.confirmation_stage === 'VOID' ? voidEmployerId : null
    clearKeypad()
    if (result.state === 'COMMITTED') clearStatement()
    setTurn(result); setError(''); setStatus('idle'); confirmation.current = result.state === 'AWAITING_CONFIRM'
    if (result.state === 'COMMITTED') navigator.vibrate?.(70)
    if (result.reply_audio_url && audio.current && (screenRef.current === 'home' ||
      (screenRef.current === 'ledger' && result.confirmation_stage === 'VOID' && voidEmployerId === selectedRef.current?.id))) {
      audio.current.src = result.reply_audio_url
      try { await audio.current.play(); if (current(context)) setStatus('speaking') } catch { if (current(context)) setStatus('idle') }
    }
    if (!current(context)) return
    await refresh(context)
    if (selected && screen === 'ledger') {
      const value = await request<Entry[]>(`/api/ledger?employer_id=${selected.id}`, {}, context)
      if (current(context)) setEntries(value)
    }
  }
  async function send(blob: Blob, filename: string) {
    const context = session.current
    if (!context.token || !current(context)) return
    clearKeypad()
    setStatus('uploading'); setError('')
    const form = new FormData(); form.append('audio', blob, filename)
    try { await receive(await request<Turn>('/api/utterance', {method: 'POST', body: form}, context), context) }
    catch (error) { failed(error, navigator.onLine ? hi.error : hi.offline) }
  }
  function stopRecording() {
    paintMicLevel(0)
    if (timer.current) clearInterval(timer.current)
    if (recorder.current?.state === 'recording') recorder.current.stop()
  }
  async function record(maxSeconds = 25) {
    const context = session.current
    if (!context.token || !current(context) || !health || health.mock || purging || screenRef.current !== 'home' || status === 'uploading' || requestingMic.current || recorder.current?.state === 'recording') return
    if (!navigator.mediaDevices?.getUserMedia || !window.MediaRecorder) return fail(hi.unsupported)
    clearKeypad()
    paintMicLevel(0)
    audio.current?.pause(); confirmation.current = false
    requestingMic.current = true
    const version = ++captureVersion.current
    try {
      const source = await navigator.mediaDevices.getUserMedia({audio: true})
      if (!current(context) || version !== captureVersion.current) {
        source.getTracks().forEach(track => track.stop())
        return
      }
      requestingMic.current = false
      stream.current = source
      const mimeType = ['audio/webm;codecs=opus', 'audio/mp4', 'audio/webm'].find(t => MediaRecorder.isTypeSupported(t))
      const mic = new MediaRecorder(source, mimeType ? {mimeType} : undefined)
      recorder.current = mic
      const chunks: Blob[] = []
      mic.ondataavailable = event => { if (event.data.size) chunks.push(event.data) }
      mic.onstop = () => {
        paintMicLevel(0)
        source.getTracks().forEach(t => t.stop()); if (timer.current) clearInterval(timer.current)
        void analyser.current?.close(); analyser.current = null
        recorder.current = null
        if (current(context) && version === captureVersion.current) {
          void send(new Blob(chunks, {type: mic.mimeType}), mic.mimeType.includes('mp4') ? 'clip.m4a' : 'clip.webm')
        }
      }
      mic.onerror = () => { if (current(context) && version === captureVersion.current) { cancelMedia(); fail(hi.micError) } }
      mic.start(); setStatus('listening'); setSeconds(0); setError(''); navigator.vibrate?.(40)
      const began = Date.now(); let silentSince = Date.now(); let heardSpeech = false
      let meter: AnalyserNode | null = null
      try {
        const context = new AudioContext(); analyser.current = context
        if (context.state === 'suspended') void context.resume().catch(() => {})
        meter = context.createAnalyser(); context.createMediaStreamSource(source).connect(meter)
        meter.fftSize = 1024
      } catch { /* The absolute recording limit still applies. */ }
      timer.current = setInterval(() => {
        if (!current(context) || version !== captureVersion.current) return
        const elapsed = (Date.now()-began)/1000; setSeconds(Math.floor(elapsed))
        if (meter) {
          const levels = new Uint8Array(meter.fftSize); meter.getByteTimeDomainData(levels)
          const rms = Math.sqrt(levels.reduce((sum, x) => sum + ((x-128)/128)**2, 0)/levels.length)
          paintMicLevel(rms)
          if (rms > 0.025) { heardSpeech = true; silentSince = Date.now() }
          if (heardSpeech && Date.now()-silentSince > 1500 && elapsed > 1) stopRecording()
        }
        if (elapsed >= maxSeconds) stopRecording()
      }, 150)
    } catch { if (current(context) && version === captureVersion.current) { cancelMedia(); fail(hi.micError) } }
  }
  async function submitKeypad(value: string) {
    const context = session.current
    const offer = turnRef.current?.keypad
    if (!offer || keypadOperation.current || !current(context) || !/^[1-9][0-9]{0,8}$/.test(value)) return
    const operation = {controller: new AbortController(), revision: offer.revision}
    keypadOperation.current = operation
    const abort = () => operation.controller.abort()
    context.controller.signal.addEventListener('abort', abort, {once: true})
    const valid = () => current(context) && keypadOperation.current === operation
      && turnRef.current?.keypad?.revision === offer.revision
    setKeypadPending(true); setStatus('uploading'); setError('')
    audio.current?.pause(); confirmation.current = false
    try {
      const result = await api<Turn>('/api/clarification/keypad', {method: 'POST',
        body: JSON.stringify({revision: offer.revision, field: offer.field, value}), signal: operation.controller.signal})
      if (valid()) await receive(result, context)
    } catch (error) {
      if (valid() && !isCancelled(error)) {
        setKeypadOpen(false)
        setTurn(t => t ? {...t, keypad: undefined} : t)
        fail(error instanceof Error && error.message === 'request_409' ? hi.keypadStale : hi.error)
      }
    } finally {
      context.controller.signal.removeEventListener('abort', abort)
      if (keypadOperation.current === operation) {
        keypadOperation.current = null
        if (current(context)) { setKeypadPending(false); setStatus('idle') }
      }
    }
  }
  async function confirm(answer: 'yes'|'no') {
    if (!turn?.batch_id) return
    const context = session.current
    setConfirmPending(true)
    audio.current?.pause(); confirmation.current = false; setStatus('uploading')
    try { await receive(await request<Turn>('/api/confirm', {method:'POST', body:JSON.stringify({batch_id:turn.batch_id, answer})}, context), context) }
    catch (error) { failed(error) }
    finally { if (current(context)) setConfirmPending(false) }
  }
  async function openLedger(employer: Employer) {
    if (keypadOperation.current) return
    cancelMedia()
    if (status !== 'uploading') setStatus('idle')
    const context = session.current
    try {
      const value = await request<Entry[]>(`/api/ledger?employer_id=${employer.id}`, {}, context)
      if (current(context)) {
        screenRef.current = 'ledger'
        cancelMedia()
        clearStatement()
        const latestMonth = value.find(e => e.kind !== 'VOID' && e.status !== 'VOIDED')?.work_date.slice(0, 7)
        const initialMonth = latestMonth && MONTH_PATTERN.test(latestMonth) ? latestMonth : currentIstMonth()
        monthRef.current = initialMonth
        selectedRef.current = employer
        setStatementMonth(initialMonth)
        setEntries(value)
        setSelected(employer)
        setScreen('ledger')
      }
    } catch (error) { failed(error) }
  }
  function changeStatementMonth(nextMonth: string) {
    clearStatement()
    monthRef.current = nextMonth
    setStatementMonth(nextMonth)
  }
  function mapStatementError(err: unknown): string {
    if (!navigator.onLine) return hi.offline
    if (err instanceof ApiError) {
      if (err.detail.startsWith('invalid_pdf_')) return hi.statementError
      if (err.detail === 'pdf_renderer_busy') return hi.statementBusy
      if (err.status === 503) return hi.statementUnavailable
      if (err.status === 413) return hi.statementTooLarge
    }
    return hi.statementError
  }
  async function prepareStatement(format: 'pdf' | 'png' = 'pdf') {
    const context = session.current
    const employer = selectedRef.current
    const targetMonth = monthRef.current
    if (!employer || !context.token || !current(context) || statementLoading) return
    if (!MONTH_PATTERN.test(targetMonth)) {
      setStatementError(hi.statementError)
      return
    }
    clearStatement()
    const reqId = ++statementSeq.current
    const controller = new AbortController()
    statementController.current = controller
    const onSessionAbort = () => controller.abort()
    context.controller.signal.addEventListener('abort', onSessionAbort, { once: true })
    setStatementLoading(true)
    setPreparingFormat(format)
    setStatementError('')
    try {
      let blob: Blob
      let filename: string
      if (format === 'png') {
        const params = new URLSearchParams({employer_id:employer.id, month:targetMonth})
        const summary = await api<StatementSummary>(`/api/statement-summary?${params}`, {signal:controller.signal})
        if (controller.signal.aborted || !current(context) || reqId !== statementSeq.current) return
        if (summary.month !== targetMonth) throw new Error('invalid_summary_month')
        blob = await renderSummaryImage(summary, hi)
        const safeEmp = employer.id.replace(/[^A-Za-z0-9_-]+/g, '').slice(0, 8) || 'emp'
        filename = `hisaab-summary-${targetMonth}-${safeEmp}.png`
      } else {
        ({blob, filename} = await apiStatementPdf(employer.id, targetMonth, controller.signal))
      }
      if (
        !current(context) ||
        controller.signal.aborted ||
        reqId !== statementSeq.current ||
        selectedRef.current?.id !== employer.id ||
        monthRef.current !== targetMonth
      ) {
        return
      }
      let file: File | null = null
      let canShare = false
      try {
        file = new File([blob], filename, { type: blob.type })
        canShare = Boolean(
          typeof navigator.share === 'function' &&
            typeof navigator.canShare === 'function' &&
            navigator.canShare({ files: [file] }),
        )
      } catch {
        file = null
        canShare = false
      }
      const url = URL.createObjectURL(blob)
      statementUrl.current = url
      setPreparedStatement({
        format,
        employerId: employer.id,
        month: targetMonth,
        filename,
        url,
        file,
        canShare,
      })
      setStatementLoading(false)
      setPreparingFormat(null)
    } catch (err) {
      if (
        !current(context) ||
        controller.signal.aborted ||
        isCancelled(err) ||
        reqId !== statementSeq.current ||
        selectedRef.current?.id !== employer.id ||
        monthRef.current !== targetMonth
      ) {
        return
      }
      setStatementLoading(false)
      setPreparingFormat(null)
      setStatementError(mapStatementError(err))
    } finally {
      context.controller.signal.removeEventListener('abort', onSessionAbort)
      if (statementController.current === controller) statementController.current = null
    }
  }
  function downloadPreparedStatement() {
    if (
      !current(session.current) ||
      !preparedStatement ||
      !selected ||
      preparedStatement.employerId !== selected.id ||
      preparedStatement.month !== statementMonth
    ) {
      return
    }
    const link = document.createElement('a')
    link.href = preparedStatement.url
    link.download = preparedStatement.filename
    link.click()
  }
  async function sharePreparedStatement() {
    const context = session.current
    const sequence = statementSeq.current
    if (
      !current(context) || sharingStatement.current ||
      !preparedStatement?.file ||
      !preparedStatement.canShare ||
      !selected ||
      preparedStatement.employerId !== selected.id ||
      preparedStatement.month !== statementMonth
    ) {
      return
    }
    sharingStatement.current = true
    try {
      await navigator.share({
        files: [preparedStatement.file],
        title: `${preparedStatement.format === 'png' ? hi.summaryTitle : hi.statement} · ${selected.name}`,
      })
    } catch (err) {
      if (err instanceof DOMException && err.name === 'AbortError') return
      if (current(context) && sequence === statementSeq.current) setStatementError(hi.statementError)
    } finally {
      sharingStatement.current = false
    }
  }
  async function start() {
    const context = session.current
    setStatus('uploading'); setError('')
    try {
      const profile = await api<{token: string}>('/api/profile', {method:'POST', body:JSON.stringify({access_code:code.trim()}), signal: context.controller.signal})
      if (!current(context)) return
      localStorage.setItem('hisaab-token', profile.token)
      resetSession(profile.token)
    } catch (error) {
      if (current(context)) failed(error, error instanceof Error && error.message === 'request_403' ? hi.accessRejected : hi.error)
    }
  }

  async function removeProfile() {
    if (purging || !session.current.token) return
    // Cancel the old session's requests and discard any active recording before
    // deletion starts. Its onstop callback must never upload discarded audio.
    const context = renewSession(session.current.token)
    clearStatement()
    cancelMedia(); setPurging(true); setStatus('uploading')
    try {
      await request('/api/me', {method:'DELETE'}, context)
      if (!current(context)) return
      if (localStorage.getItem('hisaab-token') === context.token) localStorage.removeItem('hisaab-token')
      resetSession(null)
    } catch (error) { if (current(context)) { setPurging(false); failed(error) } }
  }
  async function runTurn(path: string) {
    const context = session.current
    const voidEmployerId = screenRef.current === 'ledger' && path.endsWith('/void') ? selectedRef.current?.id ?? null : null
    setStatus('uploading')
    try { await receive(await request<Turn>(path, {method:'POST'}, context), context, voidEmployerId) }
    catch (error) { failed(error) }
  }
  async function exportData() {
    const context = session.current
    try {
      const data = await request('/api/export.json', {}, context)
      if (!current(context)) return
      const url = URL.createObjectURL(new Blob([JSON.stringify(data,null,2)], {type:'application/json'}))
      const link = document.createElement('a'); link.href = url; link.download = hi.exportName; link.click()
      setTimeout(() => URL.revokeObjectURL(url), 1000)
    } catch (error) { failed(error) }
  }
  async function checkIntegrity() {
    const context = session.current
    try {
      const value = await request<{status:string}>('/api/integrity', {}, context)
      if (current(context)) setIntegrity(value.status === 'OK' ? hi.integrityOk : hi.integrityBroken)
    } catch (error) { failed(error) }
  }
  async function replay(url: string) {
    const context = session.current
    if (!current(context) || !context.token || !audio.current) return
    confirmation.current = false
    audio.current.src = url
    try { await audio.current.play() } catch { if (current(context)) fail() }
  }
  const busy = purging || status === 'uploading' || status === 'listening'
  const total = employers.reduce((sum, e) => sum+e.balance_inr, 0)
  const selectedSnapshot = employers.find(e => e.id === selected?.id) ?? selected
  const activeMonthEntries = entries.filter(
    e => e.kind !== 'VOID' && e.status !== 'VOIDED' && e.work_date.startsWith(`${statementMonth}-`),
  )
  const validPrepared =
    preparedStatement &&
    selected &&
    preparedStatement.employerId === selected.id &&
    preparedStatement.month === statementMonth
      ? preparedStatement
      : null

  function paintMicLevel(rms: number) {
    // Reuse the recording analyser; visual level is not transcription confidence.
    const level = Math.max(0, Math.min(1, (rms - 0.012) * 4))
    micButton.current?.style.setProperty('--mic-level', level.toFixed(3))
  }

  function toggleSettings() {
    clearStatement()
    setDeleting(false)
    const next = screen === 'settings' ? 'home' : 'settings'
    if (next === 'settings') {
      screenRef.current = next
      cancelMedia()
      if (status !== 'uploading') setStatus('idle')
    }
    setScreen(next)
    setDeleting(false)
  }

  const draftCount = turn?.ops_preview?.length ?? 0
  const finalDraft = turn?.state === 'AWAITING_CONFIRM' && turn.confirmation_stage === 'FINAL' && draftCount > 0
  const yesLabel = finalDraft ? (draftCount === 1 ? hi.finalSaveOne : hi.finalSaveMany.replace('{count}',String(draftCount))) : hi.yes
  const review = (
    turn && <section ref={replyPanel} className={`reply${turn.state === 'AWAITING_CONFIRM' ? ' reply--confirm' : ''}${turn.state === 'COMMITTED' ? ' reply--saved' : ''}`} aria-live="polite"><h3>{turn.state === 'COMMITTED' && <Icon name="check"/>}{turn.state === 'COMMITTED' ? hi.saved : turn.state === 'ANSWERED' ? hi.balance : hi.reviewTitle}</h3>{finalDraft && <p className="draft-scope">{draftCount === 1 ? hi.draftScopeOne : hi.draftScope.replace('{count}',String(draftCount))}</p>}{turn.state === 'AWAITING_CONFIRM' && ['IDENTITY','PLAUSIBILITY','DUPLICATE'].includes(turn.confirmation_stage ?? '') && <p className="acknowledgement-note">{hi.acknowledging}</p>}{language === 'en' ? <EnglishReview turn={turn}/> : <><p>{turn.reply_text}</p>{turn.ops_preview && <OperationFields ops={turn.ops_preview} language="hi"/>}</>}{turn.audio_unavailable && <small>{hi.audioMissing}</small>}
          {turn.reply_audio_url && <button className="quiet icon-action" disabled={busy} onClick={()=>void replay(turn.reply_audio_url!)}><Icon name="play"/>{hi.replay}</button>}
          {turn.state === 'AWAITING_CONFIRM' && <div className="confirm"><button className="yes" disabled={busy || confirmPending} onClick={()=>void confirm('yes')}>{confirmPending ? hi.confirming : yesLabel}</button><button className="no" disabled={busy || confirmPending} onClick={()=>void confirm('no')}>{hi.no}</button></div>}
          {turn.state === 'NEEDS_CLARIFICATION' && turn.keypad && ['rate','amount'].includes(turn.keypad.field) && (keypadOpen
            ? <Keypad key={`${profileToken}:${turn.keypad.revision}`} field={turn.keypad.field} pending={keypadPending}
                strings={hi} onSubmit={value => void submitKeypad(value)} onCancel={() => {setKeypadOpen(false); requestAnimationFrame(() => keypadButton.current?.focus())}}/>
            : <button ref={keypadButton} disabled={busy} onClick={() => setKeypadOpen(true)}>{hi.keypadOpen}</button>)}
          {turn.retry_allowed && <button className="icon-action" disabled={busy} onClick={()=>void runTurn(`/api/utterance/${turn.utterance_id}/retry`)}><Icon name="refresh"/>{hi.retry}</button>}</section>
  )

  return <div className={`app${started ? ' app--started' : ''}${screen === 'settings' ? ' app--settings' : ''}${screen === 'ledger' ? ' app--ledger' : ''}`}>
    <header><a className="brand" href="/" onClick={e => {if (keypadPending) e.preventDefault()}} aria-label={hi.brand}><span className="brand-icon"><Icon name="ledger"/></span>{hi.brand}</a>
      <div className="header-actions"><label className="language-picker"><span className="sr-only">Interface language</span><select aria-label="Interface language" value={language} onChange={e=>setLanguage(e.target.value as 'hi'|'en')}><option value="hi">हिन्दी</option><option value="en">English / &#2361;&#2367;&#2344;&#2381;&#2342;&#2368;</option></select></label>{started && <button className="quiet settings-nav" disabled={keypadPending} onClick={toggleSettings}>{screen !== 'settings' && <Icon name="settings"/>}{screen === 'settings' ? hi.back : hi.settings}</button>}</div></header>
    <main>
      {screen !== 'settings' && <div className="app-notices">{health?.mock && <div className="mock-note">{hi.mock}</div>}
      {language === 'en' && screen === 'home' && <p className="language-note">{hi.voiceNotice}</p>}</div>}
      {!started ? <section className="welcome"><p className="eyebrow">{hi.private}</p><h1>{hi.tagline}</h1><p>{hi.welcome}</p><p>{hi.intro}</p>
        <label htmlFor="code">{hi.access}</label><input id="code" type="password" autoComplete="off" value={code} onChange={e=>setCode(e.target.value)} placeholder={hi.codeHint}/>
        <button className="primary" disabled={busy || !health} onClick={()=>void start()}>{hi.start}</button><p className="hint">{hi.micHelp}</p></section> : <><div className={`workspace${screen === 'settings' ? ' workspace--settings' : ''}${screen === 'ledger' ? ' workspace--ledger' : ''}`}><div className="workspace-content">
        {screen === 'home' && <><div className="screen-heading"><h1>{hi.home}</h1></div><section className="total">{health?.mock && <span className="practice-balance">{hi.practiceBalance}</span>}<div><span>{hi.balance}</span><strong className={Math.abs(total) >= 1000000 ? "money--long" : undefined}>{money(total)}</strong></div><div className={`overview-stats${employers.some(e => Math.abs(e.earned) >= 1000000 || Math.abs(e.received) >= 1000000) ? ' overview-stats--large' : ''}`}><span>{hi.earned}<strong>{money(employers.reduce((sum,e)=>sum+e.earned,0))}</strong></span><span>{hi.received}<strong>{money(employers.reduce((sum,e)=>sum+e.received,0))}</strong></span></div></section>
          <div className="section-heading"><h2>{hi.employerTitle}</h2></div><p className="hint">{hi.employerHint}</p>
          {employers.length ? <div className="employer-list">{employers.map(e=><button className={`employer${Math.abs(e.balance_inr) >= 1000000 ? ' employer--large' : ''}`} disabled={keypadPending} key={e.id} onClick={()=>void openLedger(e)}><span className="avatar" aria-hidden="true">{e.name[0]}</span><span><strong>{e.name}</strong><small>{e.days_total} {hi.days}</small></span><span className="amount">{money(e.balance_inr)}<small>{hi.balance} ›</small></span></button>)}</div> : <section className="empty"><span className="empty-mark"><Icon name="ledger"/></span><h2>{hi.empty}</h2><p>{hi.example}</p></section>}</>}
        {screen === 'ledger' && <><button className="quiet" disabled={keypadPending} onClick={()=>{clearStatement(); setScreen('home')}}>{hi.back}</button><h1>{selected?.name}</h1>
          {selectedSnapshot && <section className="ledger-summary">{health?.mock && <p className="practice-balance">{hi.practiceBalance}</p>}<span>{hi.balance}</span><strong className={Math.abs(selectedSnapshot.balance_inr) >= 1000000 ? "money--long" : undefined}>{money(selectedSnapshot.balance_inr)}</strong><div className={`overview-stats${employers.some(e => Math.abs(e.earned) >= 1000000 || Math.abs(e.received) >= 1000000) ? ' overview-stats--large' : ''}`}><span>{hi.earned}<strong>{money(selectedSnapshot.earned)}</strong></span><span>{hi.received}<strong>{money(selectedSnapshot.received)}</strong></span></div></section>}
          {turn?.state === 'AWAITING_CONFIRM' && turn.confirmation_stage === 'VOID' && ledgerVoidEmployer.current === selected?.id && <div className="ledger-review">{review}</div>}
          <div className="section-heading"><h2>{hi.ledger}</h2><span>{entries.length}</span></div>
          {!entries.length && <p>{hi.noEntries}</p>}<div className="entry-list">{entries.map(e=><article className={`entry${e.status === 'VOIDED' || e.kind === 'VOID' ? ' entry--voided' : ''}`} key={e.id}>
            <span className={`entry-mark entry-mark--${e.kind.toLowerCase()}`}><Icon name={e.kind === 'WORK' ? 'work' : e.kind === 'VOID' ? 'trash' : 'payment'}/></span>
            <div className="entry-content"><small>{displayDate(e.work_date,language)}{e.status === 'VOIDED' ? ` · ${hi.voided}` : ''}</small><div className="entry-values"><strong>{e.kind === 'WORK' ? hi.work : e.kind === 'PAYMENT' ? hi.payment : e.kind === 'ADVANCE' ? hi.advance : hi.void}</strong><strong>{money(e.amount_inr)}</strong></div>
            {e.keypad_inputs?.map((input,index) => <small key={index}>{input.field === 'rate' ? hi.keypadRecordedRate : hi.keypadRecordedAmount} {money(input.value_inr)}</small>)}<div className="entry-actions">{e.audio_url && <button className="icon-action" disabled={busy} onClick={()=>void replay(e.audio_url!)}><Icon name="play"/>{hi.original}</button>}
            {e.kind !== 'VOID' && e.status !== 'VOIDED' && <button className="entry-remove" disabled={busy} onClick={()=>void runTurn(`/api/entries/${e.id}/void`)}>{hi.undo}</button>}</div></div></article>)}</div>
          {selected && <section className="statement-box" aria-label={hi.statement} aria-busy={statementLoading}>
            <div className="statement-header"><h2>{hi.statementSection}</h2><small>{selected.name}</small></div>
            <div className="statement-controls">
              <label htmlFor="statement-month">{hi.statementMonth}</label>
              <input id="statement-month" type="month" value={statementMonth} disabled={busy} onChange={e=>changeStatementMonth(e.target.value)}/>
              <button className="primary icon-action" disabled={busy || statementLoading || !statementMonth} onClick={()=>void prepareStatement()}>
                <Icon name={preparingFormat === 'pdf' ? 'spinner' : 'file'}/>{preparingFormat === 'pdf' ? hi.statementPreparing : hi.statementPrepare}
              </button>
              <button className="icon-action" disabled={busy || statementLoading || !statementMonth} onClick={()=>void prepareStatement('png')}><Icon name={preparingFormat === 'png' ? 'spinner' : 'image'}/>{preparingFormat === 'png' ? hi.summaryPreparing : hi.summaryPrepare}</button>
            </div>
            {!activeMonthEntries.length && <p className="hint" role="note">{hi.statementEmptyMonth}</p>}
            {validPrepared && <div className="statement-ready" role="status">
              <p>{hi.statementReady} ({validPrepared.month})</p>
              <div className="statement-actions">
                <button className="yes icon-action" disabled={busy} onClick={downloadPreparedStatement}><Icon name="download"/>{validPrepared.format === 'png' ? hi.summaryDownload : hi.statementDownload}</button>
                {validPrepared.canShare && <button className="icon-action" disabled={busy} onClick={()=>void sharePreparedStatement()}><Icon name="share"/>{validPrepared.format === 'png' ? hi.summaryShare : hi.statementShare}</button>}
              </div>
              {validPrepared.format === 'png' && <><p className="hint">{hi.summaryPrivacy}</p><img className="summary-preview" src={validPrepared.url} alt={hi.summaryTitle}/></>}
            </div>}
            {statementError && <p className="error" role="alert">{displayText(statementError)}</p>}
          </section>}
          </>}
        {screen === 'settings' && <><div className="screen-heading"><p className="eyebrow">{hi.private}</p><h1>{hi.settings}</h1><p className="settings-intro">{hi.privacy}</p></div><div className="settings-list">
          <section className="settings-section"><span className="settings-icon"><Icon name="download"/></span><div><h2>{hi.settingsData}</h2><p className="hint">{hi.exportHelp}</p><button onClick={()=>void exportData()}><Icon name="download"/>{hi.export}</button></div></section>
          <section className="settings-section"><span className="settings-icon"><Icon name="shield"/></span><div><h2>{hi.settingsRecords}</h2><p className="hint">{hi.settingsRecordsHelp}</p><button onClick={()=>void checkIntegrity()}><Icon name="shield"/>{hi.integrity}</button><p className="integrity-result" role="status">{displayText(integrity)}</p></div></section>
          <section className="settings-section settings-section--danger"><span className="settings-icon"><Icon name="trash"/></span><div><h2>{hi.settingsDelete}</h2><p className="hint">{hi.settingsDeleteHelp}</p><button ref={deleteTrigger} className="danger" disabled={purging} onClick={()=>setDeleting(true)}><Icon name="trash"/>{hi.delete}</button>{deleting && <div role="alertdialog" aria-label={hi.delete} aria-describedby="delete-review-warning" onKeyDown={event=>{if(event.key === 'Escape' && !purging){event.preventDefault(); event.stopPropagation(); cancelDeletion()}}}><p id="delete-review-warning">{hi.deleteConfirm}</p><button className="danger" disabled={purging} onClick={()=>void removeProfile()}>{hi.deleteYes}</button><button ref={deleteCancel} disabled={purging} onClick={cancelDeletion}>{hi.cancel}</button></div>}</div></section></div></>}
        </div>{screen === 'home' && <aside className="workspace-assistant"><div className="assistant-heading"><span className="assistant-mark"><Icon name="mic"/></span><h2>{hi.conversationTitle}</h2></div>
    {started && <footer className={`capture-dock capture-dock--${status}${health?.mock ? ' capture-dock--mock' : ''}`}><div role="status">{status === 'listening' ? `${hi.listening} ${seconds}/25 ${hi.seconds}` : status === 'uploading' ? hi.uploading : status === 'speaking' ? hi.speaking : hi.idle}</div>
      {!health?.mock && <button ref={micButton} className={`mic ${status==='listening'?'recording':''}`} disabled={!health || purging || status==='uploading'} aria-label={status==='listening'?hi.stop:hi.talk} onClick={()=>status==='listening'?stopRecording():void record()}>{status==='listening'?'■':<svg viewBox="0 0 32 32" aria-hidden="true"><rect x="11" y="3" width="10" height="17" rx="5"/><path d="M6 15v2a10 10 0 0 0 20 0v-2M16 27v4M10 31h12" fill="none" stroke="currentColor" strokeWidth="2.5"/></svg>}</button>}
      <small>{turn?.state==='AWAITING_CONFIRM'?hi.ready:hi.talk}</small></footer>}
        {review}

        <details className="voice-example"><summary>{hi.voiceExample}</summary><p lang="hi">{hindi.example}</p>{language === 'en' && <p lang="en">{en.example}</p>}</details>
        {health?.mock && screen === 'home' && <section className="mock-tools"><p>{hi.mockDetail}</p>{turn?.state === 'AWAITING_CONFIRM' && <p className="practice-pending" role="note">{hi.practicePending}</p>}{[['sample.wav',hi.mockAdd],['balance.wav',hi.mockBalance],['undo.wav',hi.mockUndo],['keypad-rate.wav',hi.mockKeypad]].map(([file,label])=><button disabled={busy || turn?.state === 'AWAITING_CONFIRM'} key={file} onClick={()=>void send(mockAudio(),file)}>{label}</button>)}</section>}
        </aside>}</div></>}
      {error && <p className="error" role="alert">{displayText(error)}</p>}
    </main>
    <audio ref={audio} onEnded={()=>{if(!current(session.current) || !session.current.token) return;setStatus('idle');if(confirmation.current && health?.confirm_by_voice && !health.mock){confirmation.current=false;void record(4)}}} onError={()=>{if(current(session.current) && session.current.token) setStatus('idle')}}/>
  </div>
}
