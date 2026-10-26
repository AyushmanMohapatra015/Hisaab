import { StrictMode, useEffect, useRef, useState } from 'react'
import { createRoot } from 'react-dom/client'
import { api, mockAudio } from './api'
import { hi } from './strings.hi'
import './style.css'

type Employer = {id: string; name: string; balance_inr: number; days_total: number; earned: number; received: number}
type Turn = {state: string; reply_text: string; reply_audio_url?: string; batch_id?: string; utterance_id?: string; retry_allowed: boolean; audio_unavailable?: boolean}
type Entry = {id: string; kind: string; work_date: string; amount_inr: number; status: string; audio_url?: string}
type Health = {mock: boolean; confirm_by_voice: boolean}
const money = (n: number) => new Intl.NumberFormat('hi-IN', {style: 'currency', currency: 'INR', maximumFractionDigits: 0}).format(n)

function App() {
  const [started, setStarted] = useState(Boolean(localStorage.getItem('hisaab-token')))
  const [health, setHealth] = useState<Health | null>(null)
  const [employers, setEmployers] = useState<Employer[]>([])
  const [turn, setTurn] = useState<Turn | null>(null)
  const [status, setStatus] = useState<'idle'|'listening'|'uploading'|'speaking'>('idle')
  const [error, setError] = useState('')
  const [code, setCode] = useState('')
  const [screen, setScreen] = useState<'home'|'settings'|'ledger'>('home')
  const [selected, setSelected] = useState<Employer | null>(null)
  const [entries, setEntries] = useState<Entry[]>([])
  const [deleting, setDeleting] = useState(false)
  const [seconds, setSeconds] = useState(0)
  const [integrity, setIntegrity] = useState('')
  const audio = useRef<HTMLAudioElement>(null)
  const recorder = useRef<MediaRecorder | null>(null)
  const stream = useRef<MediaStream | null>(null)
  const timer = useRef<ReturnType<typeof setInterval> | null>(null)
  const analyser = useRef<AudioContext | null>(null)
  const confirmation = useRef(false)

  const fail = (message: string = hi.error) => { setError(message); setStatus('idle'); navigator.vibrate?.([80, 50, 80]) }
  async function refresh() { setEmployers(await api<Employer[]>('/api/employers')) }
  useEffect(() => {
    api<Health>('/api/health').then(setHealth).catch(() => fail())
    if (started) refresh().catch(() => { if (!localStorage.getItem('hisaab-token')) setStarted(false); fail() })
  }, [started])
  useEffect(() => () => {
    if (recorder.current?.state === 'recording') recorder.current.stop()
    stream.current?.getTracks().forEach(t => t.stop())
    if (timer.current) clearInterval(timer.current)
    void analyser.current?.close()
  }, [])

  async function receive(result: Turn) {
    setTurn(result); setError(''); setStatus('idle'); confirmation.current = result.state === 'AWAITING_CONFIRM'
    if (result.state === 'COMMITTED') navigator.vibrate?.(70)
    if (result.reply_audio_url && audio.current) {
      audio.current.src = result.reply_audio_url
      try { await audio.current.play(); setStatus('speaking') } catch { setStatus('idle') }
    }
    await refresh()
    if (selected && screen === 'ledger') setEntries(await api<Entry[]>(`/api/ledger?employer_id=${selected.id}`))
  }
  async function send(blob: Blob, filename: string) {
    setStatus('uploading'); setError('')
    const form = new FormData(); form.append('audio', blob, filename)
    try { await receive(await api<Turn>('/api/utterance', {method: 'POST', body: form})) }
    catch { fail(navigator.onLine ? hi.error : hi.offline) }
  }
  function stopRecording() {
    if (timer.current) clearInterval(timer.current)
    if (recorder.current?.state === 'recording') recorder.current.stop()
  }
  async function record(maxSeconds = 25) {
    if (health?.mock || status === 'uploading') return
    if (!navigator.mediaDevices?.getUserMedia || !window.MediaRecorder) return fail(hi.unsupported)
    audio.current?.pause(); confirmation.current = false
    try {
      const source = await navigator.mediaDevices.getUserMedia({audio: true})
      stream.current = source
      const mimeType = ['audio/webm;codecs=opus', 'audio/mp4', 'audio/webm'].find(t => MediaRecorder.isTypeSupported(t))
      const mic = new MediaRecorder(source, mimeType ? {mimeType} : undefined)
      recorder.current = mic
      const chunks: Blob[] = []
      mic.ondataavailable = event => { if (event.data.size) chunks.push(event.data) }
      mic.onstop = () => {
        source.getTracks().forEach(t => t.stop()); if (timer.current) clearInterval(timer.current)
        void analyser.current?.close(); analyser.current = null
        void send(new Blob(chunks, {type: mic.mimeType}), mic.mimeType.includes('mp4') ? 'clip.m4a' : 'clip.webm')
      }
      mic.onerror = () => { source.getTracks().forEach(t => t.stop()); fail(hi.micError) }
      mic.start(); setStatus('listening'); setSeconds(0); setError(''); navigator.vibrate?.(40)
      const began = Date.now(); let silentSince = Date.now(); let heardSpeech = false
      let meter: AnalyserNode | null = null
      try {
        const context = new AudioContext(); analyser.current = context
        meter = context.createAnalyser(); context.createMediaStreamSource(source).connect(meter)
        meter.fftSize = 1024
      } catch { /* The absolute recording limit still applies. */ }
      timer.current = setInterval(() => {
        const elapsed = (Date.now()-began)/1000; setSeconds(Math.floor(elapsed))
        if (meter) {
          const levels = new Uint8Array(meter.fftSize); meter.getByteTimeDomainData(levels)
          const rms = Math.sqrt(levels.reduce((sum, x) => sum + ((x-128)/128)**2, 0)/levels.length)
          if (rms > 0.025) { heardSpeech = true; silentSince = Date.now() }
          if (heardSpeech && Date.now()-silentSince > 1500 && elapsed > 1) stopRecording()
        }
        if (elapsed >= maxSeconds) stopRecording()
      }, 150)
    } catch { stream.current?.getTracks().forEach(t => t.stop()); fail(hi.micError) }
  }
  async function confirm(answer: 'yes'|'no') {
    if (!turn?.batch_id) return
    audio.current?.pause(); confirmation.current = false; setStatus('uploading')
    try { await receive(await api<Turn>('/api/confirm', {method:'POST', body:JSON.stringify({batch_id:turn.batch_id, answer})})) }
    catch { fail() }
  }
  async function openLedger(employer: Employer) {
    try { setEntries(await api<Entry[]>(`/api/ledger?employer_id=${employer.id}`)); setSelected(employer); setScreen('ledger') }
    catch { fail() }
  }
  async function start() {
    setStatus('uploading')
    try {
      const profile = await api<{token: string}>('/api/profile', {method:'POST', body:JSON.stringify({access_code:code})})
      localStorage.setItem('hisaab-token', profile.token); setStarted(true); setStatus('idle')
    } catch { fail() }
  }
  const busy = status === 'uploading' || status === 'listening'
  const total = employers.reduce((sum, e) => sum+e.balance_inr, 0)

  return <div className="app">
    <header><a className="brand" href="/" aria-label={hi.brand}><span className="brand-icon">▤</span>{hi.brand}<small>HISAAB</small></a>
      {started && <button className="quiet" onClick={() => {setScreen(screen === 'settings' ? 'home' : 'settings'); setDeleting(false)}}>{screen === 'settings' ? hi.back : hi.settings}</button>}</header>
    <main>
      {health?.mock && <div className="mock-note">{hi.mock}</div>}
      {!started ? <section className="welcome"><p className="eyebrow">{hi.private}</p><h1>{hi.tagline}</h1><p>{hi.welcome}</p><p>{hi.intro}</p>
        <label htmlFor="code">{hi.access}</label><input id="code" type="password" autoComplete="off" value={code} onChange={e=>setCode(e.target.value)} placeholder={hi.codeHint}/>
        <button className="primary" disabled={busy || !health} onClick={()=>void start()}>{hi.start}</button><p className="hint">{hi.micHelp}</p></section> : <>
        {screen === 'home' && <><p className="eyebrow">{hi.private}</p><h1>{hi.home}</h1><section className="total"><div><span>{hi.balance}</span><strong>{money(total)}</strong></div><span className="seal" aria-hidden="true">✓</span><p>{hi.tagline}</p></section>
          <div className="section-heading"><h2>{hi.employerTitle}</h2><span>{employers.length}</span></div><p className="hint">{hi.employerHint}</p>
          {employers.length ? <div className="employer-list">{employers.map(e=><button className="employer" key={e.id} onClick={()=>void openLedger(e)}><span className="avatar">{e.name[0]}</span><span><strong>{e.name}</strong><small>{e.days_total} {hi.days}</small></span><span className="amount">{money(e.balance_inr)}<small>{hi.balance} ↗</small></span></button>)}</div> : <section className="empty"><span aria-hidden="true">▤</span><h2>{hi.empty}</h2><p>{hi.example}</p></section>}</>}
        {screen === 'ledger' && <><button className="quiet" onClick={()=>setScreen('home')}>{hi.back}</button><h1>{selected?.name}</h1><h2>{hi.ledger}</h2>
          {!entries.length && <p>{hi.noEntries}</p>}{entries.map(e=><article className="entry" key={e.id}><small>{e.work_date} · {e.status === 'VOIDED' ? hi.voided : ''}</small><div><strong>{e.kind === 'WORK' ? hi.work : e.kind === 'PAYMENT' ? hi.payment : e.kind === 'ADVANCE' ? hi.advance : hi.void}</strong><strong>{money(e.amount_inr)}</strong></div>
            {e.audio_url && <button onClick={()=>{if(audio.current){audio.current.src=e.audio_url!;void audio.current.play().catch(()=>fail())}}}>{hi.original}</button>}
            {e.kind !== 'VOID' && e.status !== 'VOIDED' && <button disabled={busy} onClick={()=>{setStatus('uploading'); void api<Turn>(`/api/entries/${e.id}/void`,{method:'POST'}).then(receive).catch(()=>fail())}}>{hi.undo}</button>}</article>)}</>}
        {screen === 'settings' && <><h1>{hi.settings}</h1><p>{hi.privacy}</p><div className="settings-list"><button onClick={()=>void api('/api/export.json').then(data=>{const url=URL.createObjectURL(new Blob([JSON.stringify(data,null,2)],{type:'application/json'}));const link=document.createElement('a');link.href=url;link.download=hi.exportName;link.click();setTimeout(()=>URL.revokeObjectURL(url),1000)}).catch(()=>fail())}>{hi.export}</button>
          <button onClick={()=>void api<{status:string}>('/api/integrity').then(r=>setIntegrity(r.status==='OK'?hi.integrityOk:hi.integrityBroken)).catch(()=>fail())}>{hi.integrity}</button><p role="status">{integrity}</p>
          <button className="danger" onClick={()=>setDeleting(true)}>{hi.delete}</button>{deleting && <div role="alertdialog" aria-label={hi.delete}><p>{hi.deleteConfirm}</p><button className="danger" onClick={()=>void api('/api/me',{method:'DELETE'}).then(()=>{localStorage.removeItem('hisaab-token');setStarted(false);setEmployers([]);setTurn(null);setScreen('home');setDeleting(false)}).catch(()=>fail())}>{hi.deleteYes}</button><button onClick={()=>setDeleting(false)}>{hi.cancel}</button></div>}</div></>}
        {health?.mock && screen === 'home' && <section className="mock-tools"><p>{hi.mockDetail}</p>{[['sample.wav',hi.mockAdd],['balance.wav',hi.mockBalance],['undo.wav',hi.mockUndo]].map(([file,label])=><button disabled={busy} key={file} onClick={()=>void send(mockAudio(),file)}>{label}</button>)}</section>}
        {turn && <section className="reply" aria-live="polite"><p>{turn.reply_text}</p>{turn.audio_unavailable && <small>{hi.audioMissing}</small>}
          {turn.reply_audio_url && <button className="quiet" disabled={status==='listening'} onClick={()=>{if(audio.current){audio.current.src=turn.reply_audio_url!;void audio.current.play().catch(()=>fail())}}}>{hi.replay}</button>}
          {turn.state === 'AWAITING_CONFIRM' && <div className="confirm"><button className="yes" disabled={busy} onClick={()=>void confirm('yes')}>{hi.yes}</button><button className="no" disabled={busy} onClick={()=>void confirm('no')}>{hi.no}</button></div>}
          {turn.retry_allowed && <button disabled={busy} onClick={()=>{setStatus('uploading');void api<Turn>(`/api/utterance/${turn.utterance_id}/retry`,{method:'POST'}).then(receive).catch(()=>fail())}}>{hi.retry}</button>}</section>}
      </>}
      {error && <p className="error" role="alert">{error}</p>}
    </main>
    {started && <footer><div role="status">{status === 'listening' ? `${hi.listening} ${seconds}/25 ${hi.seconds}` : status === 'uploading' ? hi.uploading : status === 'speaking' ? hi.speaking : hi.idle}</div>
      {!health?.mock && <button className={`mic ${status==='listening'?'recording':''}`} disabled={status==='uploading'} aria-label={status==='listening'?hi.stop:hi.talk} onClick={()=>status==='listening'?stopRecording():void record()}>{status==='listening'?'■':<svg viewBox="0 0 32 32" aria-hidden="true"><rect x="11" y="3" width="10" height="17" rx="5"/><path d="M6 15v2a10 10 0 0 0 20 0v-2M16 27v4M10 31h12" fill="none" stroke="currentColor" strokeWidth="2.5"/></svg>}</button>}
      <small>{turn?.state==='AWAITING_CONFIRM'?hi.ready:hi.talk}</small></footer>}
    <audio ref={audio} onEnded={()=>{setStatus('idle');if(confirmation.current && health?.confirm_by_voice && !health.mock){confirmation.current=false;void record(4)}}} onError={()=>setStatus('idle')}/>
  </div>
}

createRoot(document.getElementById('root')!).render(<StrictMode><App/></StrictMode>)
