import { useEffect, useRef, useState } from 'react'
import { ApiError, api, apiStatementPdf, mockAudio, sessionExpiredEvent } from '../api'
import { hi } from '../strings.hi'
import { Keypad, type KeypadField } from './Keypad'
import './style.css'

type Employer = {id: string; name: string; balance_inr: number; days_total: number; earned: number; received: number}
type Turn = {state: string; reply_text: string; reply_audio_url?: string; batch_id?: string; utterance_id?: string; retry_allowed: boolean; audio_unavailable?: boolean; keypad?: {field: KeypadField; revision: string}}
type Entry = {id: string; kind: string; work_date: string; amount_inr: number; status: string; audio_url?: string; keypad_inputs?: {field: KeypadField; value_inr: number}[]}
type Health = {mock: boolean; confirm_by_voice: boolean}
const money = (n: number) => new Intl.NumberFormat('hi-IN', {style: 'currency', currency: 'INR', maximumFractionDigits: 0}).format(n)
type Session = { token: string | null; controller: AbortController }
type PreparedStatement = {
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
  const [profileToken, setProfileToken] = useState(localStorage.getItem('hisaab-token'))
  const started = Boolean(profileToken)
  const [health, setHealth] = useState<Health | null>(null)
  const [employers, setEmployers] = useState<Employer[]>([])
  const [turn, setTurn] = useState<Turn | null>(null)
  const [keypadOpen, setKeypadOpen] = useState(false)
  const [keypadPending, setKeypadPending] = useState(false)
  const keypadOperation = useRef<{controller: AbortController; revision: string} | null>(null)
  const turnRef = useRef<Turn | null>(null)
  turnRef.current = turn
  const keypadButton = useRef<HTMLButtonElement>(null)
  const [status, setStatus] = useState<'idle'|'listening'|'uploading'|'speaking'>('idle')
  const [error, setError] = useState('')
  const [code, setCode] = useState('')
  const [screen, setScreen] = useState<'home'|'settings'|'ledger'>('home')
  const [selected, setSelected] = useState<Employer | null>(null)
  const [entries, setEntries] = useState<Entry[]>([])
  const [deleting, setDeleting] = useState(false)
  const [purging, setPurging] = useState(false)
  const [seconds, setSeconds] = useState(0)
  const [integrity, setIntegrity] = useState('')
  const [statementMonth, setStatementMonth] = useState<string>(() => currentIstMonth())
  const [statementLoading, setStatementLoading] = useState(false)
  const [statementError, setStatementError] = useState('')
  const [preparedStatement, setPreparedStatement] = useState<PreparedStatement | null>(null)
  const audio = useRef<HTMLAudioElement>(null)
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
      setStatementError('')
      setPreparedStatement(null)
    }
  }
  function cancelMedia() {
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

  async function receive(result: Turn, context = session.current) {
    if (!current(context)) return
    clearKeypad()
    if (result.state === 'COMMITTED') clearStatement()
    setTurn(result); setError(''); setStatus('idle'); confirmation.current = result.state === 'AWAITING_CONFIRM'
    if (result.state === 'COMMITTED') navigator.vibrate?.(70)
    if (result.reply_audio_url && audio.current) {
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
    if (timer.current) clearInterval(timer.current)
    if (recorder.current?.state === 'recording') recorder.current.stop()
  }
  async function record(maxSeconds = 25) {
    const context = session.current
    if (!context.token || !current(context) || !health || health.mock || purging || status === 'uploading' || requestingMic.current || recorder.current?.state === 'recording') return
    if (!navigator.mediaDevices?.getUserMedia || !window.MediaRecorder) return fail(hi.unsupported)
    clearKeypad()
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
        meter = context.createAnalyser(); context.createMediaStreamSource(source).connect(meter)
        meter.fftSize = 1024
      } catch { /* The absolute recording limit still applies. */ }
      timer.current = setInterval(() => {
        if (!current(context) || version !== captureVersion.current) return
        const elapsed = (Date.now()-began)/1000; setSeconds(Math.floor(elapsed))
        if (meter) {
          const levels = new Uint8Array(meter.fftSize); meter.getByteTimeDomainData(levels)
          const rms = Math.sqrt(levels.reduce((sum, x) => sum + ((x-128)/128)**2, 0)/levels.length)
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
    audio.current?.pause(); confirmation.current = false; setStatus('uploading')
    try { await receive(await request<Turn>('/api/confirm', {method:'POST', body:JSON.stringify({batch_id:turn.batch_id, answer})}, context), context) }
    catch (error) { failed(error) }
  }
  async function openLedger(employer: Employer) {
    if (keypadOperation.current) return
    const context = session.current
    try {
      const value = await request<Entry[]>(`/api/ledger?employer_id=${employer.id}`, {}, context)
      if (current(context)) {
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
  async function prepareStatement() {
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
    setStatementError('')
    try {
      const { blob, filename } = await apiStatementPdf(employer.id, targetMonth, controller.signal)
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
        file = new File([blob], filename, { type: 'application/pdf' })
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
        employerId: employer.id,
        month: targetMonth,
        filename,
        url,
        file,
        canShare,
      })
      setStatementLoading(false)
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
        title: `${hi.statement} · ${selected.name}`,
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
    setStatus('uploading')
    try {
      const profile = await api<{token: string}>('/api/profile', {method:'POST', body:JSON.stringify({access_code:code}), signal: context.controller.signal})
      if (!current(context)) return
      localStorage.setItem('hisaab-token', profile.token)
      resetSession(profile.token)
    } catch (error) { if (current(context)) failed(error) }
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
    setStatus('uploading')
    try { await receive(await request<Turn>(path, {method:'POST'}, context), context) }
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

  return <div className="app">
    <header><a className="brand" href="/" onClick={e => {if (keypadPending) e.preventDefault()}} aria-label={hi.brand}><span className="brand-icon">▤</span>{hi.brand}<small>HISAAB</small></a>
      {started && <button className="quiet" disabled={keypadPending} onClick={() => {clearStatement(); setScreen(screen === 'settings' ? 'home' : 'settings'); setDeleting(false)}}>{screen === 'settings' ? hi.back : hi.settings}</button>}</header>
    <main>
      {health?.mock && <div className="mock-note">{hi.mock}</div>}
      {!started ? <section className="welcome"><p className="eyebrow">{hi.private}</p><h1>{hi.tagline}</h1><p>{hi.welcome}</p><p>{hi.intro}</p>
        <label htmlFor="code">{hi.access}</label><input id="code" type="password" autoComplete="off" value={code} onChange={e=>setCode(e.target.value)} placeholder={hi.codeHint}/>
        <button className="primary" disabled={busy || !health} onClick={()=>void start()}>{hi.start}</button><p className="hint">{hi.micHelp}</p></section> : <>
        {screen === 'home' && <><p className="eyebrow">{hi.private}</p><h1>{hi.home}</h1><section className="total"><div><span>{hi.balance}</span><strong>{money(total)}</strong></div><span className="seal" aria-hidden="true">✓</span><p>{hi.tagline}</p></section>
          <div className="section-heading"><h2>{hi.employerTitle}</h2><span>{employers.length}</span></div><p className="hint">{hi.employerHint}</p>
          {employers.length ? <div className="employer-list">{employers.map(e=><button className="employer" disabled={keypadPending} key={e.id} onClick={()=>void openLedger(e)}><span className="avatar">{e.name[0]}</span><span><strong>{e.name}</strong><small>{e.days_total} {hi.days}</small></span><span className="amount">{money(e.balance_inr)}<small>{hi.balance} ↗</small></span></button>)}</div> : <section className="empty"><span aria-hidden="true">▤</span><h2>{hi.empty}</h2><p>{hi.example}</p></section>}</>}
        {screen === 'ledger' && <><button className="quiet" disabled={keypadPending} onClick={()=>{clearStatement(); setScreen('home')}}>{hi.back}</button><h1>{selected?.name}</h1>
          {selected && <section className="statement-box" aria-label={hi.statement}>
            <div className="statement-header"><h2>{hi.statement}</h2><small>{selected.name}</small></div>
            <div className="statement-controls">
              <label htmlFor="statement-month">{hi.statementMonth}</label>
              <input id="statement-month" type="month" value={statementMonth} disabled={busy} onChange={e=>changeStatementMonth(e.target.value)}/>
              <button className="primary" disabled={busy || statementLoading || !statementMonth} onClick={()=>void prepareStatement()}>
                {statementLoading ? hi.statementPreparing : hi.statementPrepare}
              </button>
            </div>
            {!activeMonthEntries.length && <p className="hint" role="note">{hi.statementEmptyMonth}</p>}
            {validPrepared && <div className="statement-ready" role="status">
              <p>{hi.statementReady} ({validPrepared.month})</p>
              <div className="statement-actions">
                <button className="yes" disabled={busy} onClick={downloadPreparedStatement}>{hi.statementDownload}</button>
                {validPrepared.canShare && <button disabled={busy} onClick={()=>void sharePreparedStatement()}>{hi.statementShare}</button>}
              </div>
            </div>}
            {statementError && <p className="error" role="alert">{statementError}</p>}
          </section>}
          <h2>{hi.ledger}</h2>
          {!entries.length && <p>{hi.noEntries}</p>}{entries.map(e=><article className="entry" key={e.id}><small>{e.work_date} · {e.status === 'VOIDED' ? hi.voided : ''}</small><div><strong>{e.kind === 'WORK' ? hi.work : e.kind === 'PAYMENT' ? hi.payment : e.kind === 'ADVANCE' ? hi.advance : hi.void}</strong><strong>{money(e.amount_inr)}</strong></div>
            {e.keypad_inputs?.map((input,index) => <small key={index}>{input.field === 'rate' ? hi.keypadRecordedRate : hi.keypadRecordedAmount} {money(input.value_inr)}</small>)}{e.audio_url && <button disabled={busy} onClick={()=>void replay(e.audio_url!)}>{hi.original}</button>}
            {e.kind !== 'VOID' && e.status !== 'VOIDED' && <button disabled={busy} onClick={()=>void runTurn(`/api/entries/${e.id}/void`)}>{hi.undo}</button>}</article>)}</>}
        {screen === 'settings' && <><h1>{hi.settings}</h1><p>{hi.privacy}</p><div className="settings-list"><button onClick={()=>void exportData()}>{hi.export}</button>
          <button onClick={()=>void checkIntegrity()}>{hi.integrity}</button><p role="status">{integrity}</p>
          <button className="danger" onClick={()=>setDeleting(true)}>{hi.delete}</button>{deleting && <div role="alertdialog" aria-label={hi.delete}><p>{hi.deleteConfirm}</p><button className="danger" disabled={purging} onClick={()=>void removeProfile()}>{hi.deleteYes}</button><button disabled={purging} onClick={()=>setDeleting(false)}>{hi.cancel}</button></div>}</div></>}
        {health?.mock && screen === 'home' && <section className="mock-tools"><p>{hi.mockDetail}</p>{[['sample.wav',hi.mockAdd],['balance.wav',hi.mockBalance],['undo.wav',hi.mockUndo],['keypad-rate.wav',hi.mockKeypad]].map(([file,label])=><button disabled={busy} key={file} onClick={()=>void send(mockAudio(),file)}>{label}</button>)}</section>}
        {turn && <section className="reply" aria-live="polite"><p>{turn.reply_text}</p>{turn.audio_unavailable && <small>{hi.audioMissing}</small>}
          {turn.reply_audio_url && <button className="quiet" disabled={busy} onClick={()=>void replay(turn.reply_audio_url!)}>{hi.replay}</button>}
          {turn.state === 'AWAITING_CONFIRM' && <div className="confirm"><button className="yes" disabled={busy} onClick={()=>void confirm('yes')}>{hi.yes}</button><button className="no" disabled={busy} onClick={()=>void confirm('no')}>{hi.no}</button></div>}
          {turn.state === 'NEEDS_CLARIFICATION' && turn.keypad && ['rate','amount'].includes(turn.keypad.field) && (keypadOpen
            ? <Keypad key={`${profileToken}:${turn.keypad.revision}`} field={turn.keypad.field} pending={keypadPending}
                onSubmit={value => void submitKeypad(value)} onCancel={() => {setKeypadOpen(false); requestAnimationFrame(() => keypadButton.current?.focus())}}/>
            : <button ref={keypadButton} disabled={busy} onClick={() => setKeypadOpen(true)}>{hi.keypadOpen}</button>)}
          {turn.retry_allowed && <button disabled={busy} onClick={()=>void runTurn(`/api/utterance/${turn.utterance_id}/retry`)}>{hi.retry}</button>}</section>}
      </>}
      {error && <p className="error" role="alert">{error}</p>}
    </main>
    {started && <footer><div role="status">{status === 'listening' ? `${hi.listening} ${seconds}/25 ${hi.seconds}` : status === 'uploading' ? hi.uploading : status === 'speaking' ? hi.speaking : hi.idle}</div>
      {!health?.mock && <button className={`mic ${status==='listening'?'recording':''}`} disabled={!health || purging || status==='uploading'} aria-label={status==='listening'?hi.stop:hi.talk} onClick={()=>status==='listening'?stopRecording():void record()}>{status==='listening'?'■':<svg viewBox="0 0 32 32" aria-hidden="true"><rect x="11" y="3" width="10" height="17" rx="5"/><path d="M6 15v2a10 10 0 0 0 20 0v-2M16 27v4M10 31h12" fill="none" stroke="currentColor" strokeWidth="2.5"/></svg>}</button>}
      <small>{turn?.state==='AWAITING_CONFIRM'?hi.ready:hi.talk}</small></footer>}
    <audio ref={audio} onEnded={()=>{if(!current(session.current) || !session.current.token) return;setStatus('idle');if(confirmation.current && health?.confirm_by_voice && !health.mock){confirmation.current=false;void record(4)}}} onError={()=>{if(current(session.current) && session.current.token) setStatus('idle')}}/>
  </div>
}
