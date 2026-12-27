import { createPortal } from 'react-dom'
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
const tips: Record<string,string> = {
  'Requires a win in': 'Win the selected event to unlock this one. Leave it open for an immediate start.',
  'Stock AI preset': 'Copies the driver level and reference pace. Your grid, rewards and player rules stay unchanged.',
  'AI licence level': 'Driver strength runs from B to S. This does not require a player licence or set the reward tier.',
  'Fast end (s)': 'Lower seconds favour faster vanilla opponents. Pace uses Special Stage Route 5 and Laguna Seca as benchmarks. It sets no lap goal here.',
  'Slow end (s)': 'The slower reference time must equal or exceed the fast end. Pace does not reselect your custom kits.',
  'Opponent limits': 'Only the displayed limits filter and rank opponents. Switching off a limit clears its range and target. Re-enabling it restores defaults.',
  'Grid size': 'Total starters including you. A grid of 16 has 15 opponent slots.',
  'Opponent class': 'Filters rival builds only. Racing includes factory racers and fitted Racing Modifications.',
  'Graded part tier': 'Sets the grade of the part GT99 picks. With a prize car this applies to possible bonuses. Without a car it sets the first-win part.',
  'Prize car': 'Select a car to award for winning the event. Credits and part grade are configured separately.',
  'Championship title bonus': 'Extra credits for winning the championship overall.',
  'Tyres for all opponents': 'Replaces both axles on every rival, including pinned kits. Leave unchanged to retain each kit’s own grip and wear.',
  'Required tyres (both axles)': 'The player must fit this compound front and rear. Set rival tyres separately.',
  'Tyre cap': 'Limits the player’s tyre category. Use required tyres for a specific compound.',
  'Tuning': 'Checks the player’s fitted parts. Select Racing Modification Required to exclude unconverted cars.',
  'Grid seed · tie breaker': 'Changes the order of equally ranked builds without relaxing limits.',
}
export function Help({text}: {text: string}) {
  const ref = useRef<HTMLSpanElement>(null)
  const [pos, set] = useState<{left:number; top:number; above:boolean}>()
  function open() {
    const rect = ref.current!.getBoundingClientRect()
    const above = rect.bottom > window.innerHeight / 2
    set({left: Math.max(10, Math.min(rect.left - 16, window.innerWidth - 298)),
         top: above ? rect.top - 8 : rect.bottom + 8, above})
  }
  useEffect(() => {
    if (!pos) return
    const close = () => set(undefined)
    window.addEventListener('scroll',close,true)
    window.addEventListener('resize',close)
    return () => {
      window.removeEventListener('scroll',close,true)
      window.removeEventListener('resize',close)
    }
  },[pos])
  return <span ref={ref} role="note" tabIndex={0} aria-label={text}
    style={{display:'inline-grid', placeItems:'center', border:'1px solid currentColor', borderRadius:'50%', width:16,height:16,fontSize:11,lineHeight:1,cursor:'help',color:'#126878'}}
    onClick={e=>e.preventDefault()} onMouseEnter={open} onMouseLeave={()=>set(undefined)}
    onFocus={open} onBlur={()=>set(undefined)} onKeyDown={e=>{if(e.key==='Escape'){e.preventDefault();set(undefined)}}}>
    ?
    {pos && createPortal(<div role="tooltip" style={{position:'fixed',left:pos.left,top:pos.top,
      transform:pos.above?'translateY(-100%)':undefined,width:'min(288px, 92vw)',boxSizing:'border-box',
      padding:'10px 12px',background:'#101f2c',color:'#f3fbff',border:'1px solid #50828e',borderRadius:7,
      font:'13px/1.45 system-ui',boxShadow:'0 5px 20px #0007',pointerEvents:'none',zIndex:9999}}>{text}</div>,document.body)}
  </span>
}
export function Field({ label, children, hint }: { label: string; children: ReactNode; hint?: string }) {
  const tip = tips[label] ?? (/^(Power|Weight) (min|max)/.test(label)
    ? 'Player entry only. Leave blank for no limit. Rival builds use the separate Opponents settings.'
    : /^Preferred (PS|kg)$/.test(label)
    ? 'Closest measured builds rank highest. Choose a target within the inclusive minimum and maximum.'
    : /^(Minimum|Maximum) (PS|kg)$/.test(label) ? 'Inclusive limit. Choose Opponent limits to remove an entire dimension.' : undefined)
  return (
    <label className="field">
      <span>{label}{tip && <> <Help text={tip} /></>}</span>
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
