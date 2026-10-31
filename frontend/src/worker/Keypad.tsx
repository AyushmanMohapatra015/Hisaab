import { useEffect, useRef, useState } from 'react'
import { hi as hindi } from '../strings.hi'
import type {en} from '../strings.en'

export type KeypadField = 'rate' | 'amount'
type Props = {field: KeypadField; pending: boolean; strings?: typeof en; onSubmit: (value: string) => void; onCancel: () => void}

export function Keypad({field, pending, strings, onSubmit, onCancel}: Props) {
  const hi = strings ?? hindi
  const [value, setValue] = useState('')
  const input = useRef<HTMLInputElement>(null)
  const valid = /^[1-9][0-9]{0,8}$/.test(value)
  const title = field === 'rate' ? hi.keypadRate : hi.keypadAmount
  useEffect(() => { input.current?.focus() }, [])
  const change = (next: string) => { setValue(next); input.current?.focus() }
  return <section className="keypad" aria-label={title}>
    <label htmlFor="keypad-value">{title}</label>
    <input id="keypad-value" ref={input} value={value} inputMode="numeric" autoComplete="off"
      disabled={pending} aria-invalid={Boolean(value && !valid)} aria-describedby="keypad-help keypad-error"
      onChange={e => setValue(e.target.value)} onKeyDown={e => {
        if (e.key === 'Enter') { e.preventDefault(); if (valid && !pending) onSubmit(value) }
        if (e.key === 'Escape' && !pending) onCancel()
      }}/>
    <p className="keypad-preview" aria-live="polite">{valid
      ? `${hi.keypadPreview} ${new Intl.NumberFormat('hi-IN', {style: 'currency', currency: 'INR', maximumFractionDigits: 0}).format(Number(value))}`
      : hi.keypadEmpty}</p>
    <p id="keypad-error" role="alert">{value && !valid ? hi.keypadInvalid : ''}</p>
    <div className="keypad-grid">
      {['1','2','3','4','5','6','7','8','9'].map(d => <button type="button" key={d} disabled={pending} onClick={() => change(value + d)}>{d}</button>)}
      <button type="button" disabled={pending || !value} onClick={() => change('')}>{hi.keypadClear}</button>
      <button type="button" disabled={pending} onClick={() => change(value + '0')}>0</button>
      <button type="button" disabled={pending || !value} aria-label={hi.keypadBackspace} onClick={() => change(value.slice(0,-1))}>⌫</button>
    </div>
    <p id="keypad-help" className="hint">{hi.keypadHelp}</p>
    <div className="confirm">
      <button type="button" className="yes" disabled={pending || !valid} onClick={() => onSubmit(value)}>{hi.keypadSubmit}</button>
      <button type="button" disabled={pending} onClick={onCancel}>{hi.keypadCancel}</button>
    </div>
  </section>
}
