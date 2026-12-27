import { useEffect, useRef, useState, type ReactNode } from 'react'
import { X, ChevronDown, Check, TriangleAlert, ArrowUp, ArrowDown } from 'lucide-react'
import { type Validation } from './model'
export function Dialog({
  title,
  subtitle,
  children,
  close,
  wide,
  footer,
}: {
  title: string
  subtitle?: string
  children: ReactNode
  close: () => void
  wide?: boolean
  footer?: ReactNode
}) {
  const ref = useRef<HTMLDialogElement>(null)
  useEffect(() => {
    const node = ref.current!
    node.showModal()
    return () => node.close()
  }, [])
  return (
    <dialog
      ref={ref}
      className={wide ? 'wide' : ''}
      aria-label={title}
      onCancel={(e) => {
        e.preventDefault()
        close()
      }}
    >
      <header>
        <div>
          <h2>{title}</h2>
          {subtitle && <p>{subtitle}</p>}
        </div>
        <button aria-label="Close dialog" className="icon" onClick={close}>
          <X />
        </button>
      </header>
      <section className="modalbody">{children}</section>
      {footer && <footer>{footer}</footer>}
    </dialog>
  )
}
export function Field({ label, children, hint }: { label: string; children: ReactNode; hint?: string }) {
  return (
    <label className="field">
      <span>{label}</span>
      {children}
      {hint && <small>{hint}</small>}
    </label>
  )
}
export function Text({
  label,
  v,
  on,
  max = 48,
  hint,
  placeholder,
}: {
  label: string
  v: string
  on: (x: string) => void
  max?: number
  hint?: string
  placeholder?: string
}) {
  return (
    <Field label={label} hint={hint}>
      <input
        aria-label={label}
        value={v}
        maxLength={max}
        onChange={(e) => on(e.target.value)}
        placeholder={placeholder}
      />
    </Field>
  )
}
export function Num({
  label,
  v,
  on,
  min = 1,
  max = 99999,
  optional = false,
  step = 1,
}: {
  label: string
  v?: number
  on: (x: number) => void
  min?: number
  max?: number
  optional?: boolean
  step?: number
}) {
  const [empty, setEmpty] = useState(false)
  return (
    <Field label={label}>
      <input
        type="number"
        aria-label={label}
        value={empty ? '' : (v ?? '')}
        step={step}
        min={min}
        max={max}
        placeholder={optional ? 'Any' : 'Required'}
        onBlur={() => setEmpty(false)}
        onChange={(e) => {
          setEmpty(e.target.value === '')
          on(e.target.value === '' ? (optional ? (undefined as unknown as number) : 0) : +e.target.value)
        }}
      />
    </Field>
  )
}
export function Select({
  label,
  v,
  on,
  opts,
  any,
}: {
  label: string
  v?: string
  on: (x: string) => void
  opts: (string | [string, string])[]
  any?: string
}) {
  return (
    <Field label={label}>
      <div className="select">
        <select aria-label={label} value={v || ''} onChange={(e) => on(e.target.value)}>
          {any && <option value="">{any}</option>}
          {opts.map((o) => {
            const [value, text] = typeof o === 'string' ? [o, o] : o
            return (
              <option value={value} key={value}>
                {text}
              </option>
            )
          })}
        </select>
        <ChevronDown />
      </div>
    </Field>
  )
}
export function CheckState({ v }: { v?: Validation }) {
  return (
    <span className={'status ' + (!v ? '' : v.ok ? 'good' : 'bad')} title={v?.error}>
      {v?.ok ? <Check /> : v ? <TriangleAlert /> : null}
      {!v ? 'Checking…' : v.ok ? 'Valid' : 'Needs attention'}
    </span>
  )
}
export function Note({ children, err = false }: { children: ReactNode; err?: boolean }) {
  return (
    <div role={err ? 'alert' : 'note'} className={'note ' + (err ? 'error' : '')}>
      {err && <TriangleAlert />}
      <div>{children}</div>
    </div>
  )
}
export function Move({
  index,
  total,
  on,
  label,
}: {
  index: number
  total: number
  on: (d: number) => void
  label: string
}) {
  return (
    <div className="row tiny">
      {[-1, 1].map((d) => (
        <button
          key={d}
          className="icon"
          title={'Move ' + label + (d < 0 ? ' up' : ' down')}
          disabled={index + d < 0 || index + d >= total}
          onClick={() => on(d)}
        >
          {d < 0 ? <ArrowUp /> : <ArrowDown />}
        </button>
      ))}
    </div>
  )
}
