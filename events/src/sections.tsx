import { GridControls } from './GridControls'
import { PaceSettings } from './RaceSettings'
import { type ReactNode } from 'react'
import {
  Route,
  Plus,
  ChevronDown,
  Trash2,
  Flag,
  Settings2,
  Trophy,
  CarFront,
  Pin,
  Users,
  ShieldCheck,
  ListFilter,
} from 'lucide-react'
import {
  rmDefault, rmChoices, defaultTrack, sources,
  type Race, type Review, type BodyFilter, bodySnapshot, inBody,
  type Rules,
  type Pack,
  type Kit,
  type AI,
  type Pick,
  lib,
  trackMap,
  kitMap,
  carName,
  rivalLabel,
  grade,
  licenceNames,
  km,
  arraySwap,
  toggle,
  autoAI,
} from './model'
import { Help, Num, Select, Move, Text, Field, Note } from './shared'
export type Props = {
  reviews: Record<string,Review>
  race: Race
  pack: Pack
  change: (r: Partial<Race>) => void
  pick: (p: Pick) => void
  grid?: Kit[]
  legal: string[]
  error?: string
}
function Box({
  title,
  icon,
  action,
  children,
}: {
  title: string
  icon: ReactNode
  action?: ReactNode
  children: ReactNode
}) {
  return (
    <section className="box">
      <div className="boxhead">
        <h3>
          {icon}
          {title}
        </h3>
        {action}
      </div>
      {children}
    </section>
  )
}
export function Setup({ race: r, pack, change, pick }: Props) {
  const previous = pack.events.slice(0, pack.events.indexOf(r)).filter((x) => x.rounds.length === 1)
  const many = r.rounds.length > 1
  function update(i: number, round: Partial<Race['rounds'][0]>) {
    change({ rounds: r.rounds.map((x, j) => (j === i ? { ...x, ...round } : x)) })
  }
  function remove(i: number) {
    change({
      roundNames: r.roundNames.filter((_, j) => j !== i),
      rounds: r.rounds.filter((_, j) => j !== i),
      bonus: r.rounds.length === 2 ? undefined : r.bonus,
    })
  }
  const opts = previous.map((x) => [x.id, x.name] as [string, string])
  if (r.requires_win && !previous.some((x) => x.id === r.requires_win))
    opts.push([r.requires_win, 'Missing or out of order'])
  return (
    <>
      <Box title="Event details" icon={<Settings2 />}>
        <div className="pair">
          <Text label="Event name" v={r.name} on={(name) => change({ name })} />
          <Select
            label="Requires a win in"
            v={r.requires_win}
            any="No prerequisite"
            opts={many ? opts.filter((o) => o[0] === r.requires_win) : opts}
            on={(requires_win) => change({ requires_win: requires_win || undefined })}
          />
        </div>
        <p className="hint">
          {many ? 'Win links require single races. ' : ''}In GT99, open Custom Events → {pack.name}.
        </p>
      </Box>
      <Box
        title="Race schedule"
        icon={<Route />}
        action={
          <button
            disabled={r.rounds.length >= 10}
            onClick={() =>
              change({
                roundNames: [...r.roundNames, 'Round ' + (r.rounds.length + 1)],
                rounds: [...r.rounds, { track: defaultTrack, laps: 2 }],
                bonus: r.bonus ?? 5000,
              })
            }
          >
            <Plus />
            Add round
          </button>
        }
      >
        {r.rounds.map((rnd, i) => {
          const t = trackMap.get(rnd.track)
          return (
            <div className="round" key={i + ':' + rnd.track}>
              <div className="row">
                <span className="number">{String(i + 1).padStart(2, '0')}</span>
                <input
                  className="roundName"
                  aria-label={'Round ' + (i + 1) + ' name'}
                  maxLength={90}
                  placeholder="Round name"
                  value={r.roundNames[i]}
                  onChange={(e) =>
                    change({ roundNames: r.roundNames.map((n, j) => (i === j ? e.target.value : n)) })
                  }
                />
                <span className="grow" />
                {many && (
                  <>
                    <Move
                      label="round"
                      index={i}
                      total={r.rounds.length}
                      on={(d) =>
                        change({
                          rounds: arraySwap(r.rounds, i, i + d),
                          roundNames: arraySwap(r.roundNames, i, i + d),
                        })
                      }
                    />
                    <button className="icon danger" title="Remove round" onClick={() => remove(i)}>
                      <Trash2 />
                    </button>
                  </>
                )}
              </div>
              <div className="course">
                <Field label="Track">
                  <button className="pickBtn" onClick={() => pick({ kind: 'track', slot: i })}>
                    <span className="source">{rnd.track.slice(0, 3).toUpperCase()}</span>
                    <strong>{t?.name || rnd.track}</strong>
                    <span className="grow" />
                    <span className="muted">{km(t?.meters ?? null)}</span>
                    <ChevronDown />
                  </button>
                </Field>
                <Num label="Laps" max={255} v={rnd.laps} on={(laps) => update(i, { laps })} />
              </div>
            </div>
          )
        })}
        <p className="hint">
          {many
            ? 'Each round uses the same place payouts. Set a championship bonus in Rewards.'
            : 'Add a second round to create a championship.'}
        </p>
      </Box>
      <PaceSettings key={r.id} race={r} change={change} />
    </>
  )
}
function CarList({ items, edit, clear }: { items: string[]; edit: () => void; clear: () => void }) {
  return (
    <>
      <div className="row wrap">
        <button onClick={edit}>
          <ListFilter />
          {items.length ? 'Edit list (' + items.length + ')' : 'Choose cars'}
        </button>
        {items.length ? (
          <button className="flat" onClick={clear}>
            Clear list
          </button>
        ) : (
          <span className="muted">Any car within the other rules</span>
        )}
      </div>
      {items.length > 0 && (
        <div className="chips">
          {items.slice(0, 8).map((id) => (
            <span key={id} title={id}>
              {carName(id)}
            </span>
          ))}
          {items.length > 8 && <span>+{items.length - 8} more</span>}
        </div>
      )}
    </>
  )
}
function BodyChoice({label, value, reviews, set}:{label:string; value:BodyFilter; reviews:Props['reviews'];set:(next:BodyFilter)=>void}) {
  const style=value.body_v1
  const latest=bodySnapshot(style || '',reviews)
  const changed=JSON.stringify([value.body_add,value.body_remove])!==JSON.stringify([latest.body_add,latest.body_remove])
  return <>
    <Select label={label} any="Any body style" v={style} opts={[...lib.bodies, 'Open top']}
      on={next=>set(bodySnapshot(next,reviews))} />
    {style && <p className="hint">
      {lib.cars.filter(c=>inBody(c,value)).length} base models before other rules · inferred and reviewed · unknowns excluded.
      {' '}Uses the original silhouette even with RM. Open top includes convertibles and roadsters.
      {' '}Explicit IDs must also match.
      {changed && <><br/>Saved filter differs from local reviews. <button className="textbtn" onClick={()=>set(latest)}>Apply local classifications</button></>}
    </p>}
  </>
}
export function Eligibility({ race: r, change, pick, reviews }: Props) {
  const p = r.player
  function rule(k: string, v: Rules[string]) {
    const next = { ...p }
    if (v === undefined || v === '' || (Array.isArray(v) && v.length === 0)) delete next[k]
    else next[k] = v
    change({ player: next })
  }
  const groups = [
    ['Power min (PS)', 'power_min'],
    ['Power max (PS)', 'power_max'],
    ['Weight min (kg)', 'weight_min_kg'],
    ['Weight max (kg)', 'weight_max_kg'],
    ['Year from', 'year_min'],
    ['Year through', 'year_max'],
    ['Max length (mm)', 'length_max_mm'],
  ]
  const selectors: [string, string, string[]][] = [
    ['Tyre cap', 'tires_max', ['normal', 'sports']],
    ['Tuning', 'tuning', ['none', 'racing_modification']],
    ['Car class', 'car_kind', ['road', 'race']],
    ['Drivetrain', 'drivetrain', ['FF', 'FR', '4WD', 'MR']],
    ['Aspiration', 'aspiration', ['na', 'turbo']],
  ]
  const list = (k: string) => (p[k] || []) as string[]
  const rm = p.tuning === 'racing_modification'
  let known = 0,
    missing = 0
  for (const c of lib.cars) {
    if (!inBody(c,p)) continue
    if (rm && !c.rm_body) continue
    if (list('cars').length && !list('cars').includes(c.car_id)) continue
    const checks = [
      ['power', c.rated_ps],
      ['weight', c.mass_kg],
      ['year', c.year],
      ['length', c.length_mm],
    ] as const
    let uncertain = false,
      failed = false
    for (const [key, val] of checks) {
      if (rm && (key === 'power' || key === 'weight')) continue
      const low = p[key + '_min' + (key === 'weight' ? '_kg' : '')],
        high = p[key + '_max' + (key === 'weight' ? '_kg' : key === 'length' ? '_mm' : '')]
      if (low == null && high == null) continue
      if (val == null || val === 0) uncertain = true
      else if (val < Number(low ?? 0) || val > Number(high ?? Infinity)) failed = true
    }
    if (p.drivetrain) {
      if (!c.drive) uncertain = true
      else if (c.drive !== p.drivetrain) failed = true
    }
    if (list('countries').length) {
      if (!c.maker_country) uncertain = true
      else if (!list('countries').includes(c.maker_country.toUpperCase())) failed = true
    }
    if (!failed) {
      if (uncertain) missing++
      else known++
    }
  }
  return (
    <>
      <Box
        title="Player entry rules"
        icon={<ShieldCheck />}
        action={
          <button className="flat" onClick={() => change({ player: {} })}>
            Clear rules
          </button>
        }
      >
        <BodyChoice label="Player body style" reviews={reviews} value={p}
          set={next=>change({player:{...p,...next}})} />
        <div className="triples">
          {groups.map(([label, k]) => (
            <Num key={k} label={label} optional v={p[k] as number} on={(v) => rule(k, v)} />
          ))}
          <Select
            label="Required tyres (both axles)"
            opts={Object.entries(lib.compounds)}
            any="Any compound"
            v={p.tires_exact as string}
            on={(v) => rule('tires_exact', v)}
          />
          {selectors.map(([label, k, opts]) => (
            <Select
              key={k}
              label={label}
              opts={opts.map((x) => [
                x,
                x === 'race' ? 'Racing' : x === 'racing_modification'
                  ? 'Racing Modification Required'
                  : x === 'none'
                    ? 'No tuning'
                    : x === 'na'
                      ? 'NA'
                      : x[0].toUpperCase() + x.slice(1),
              ])}
              v={p[k] as string}
              on={(v) => rule(k, v)}
              any="Any"
            />
          ))}
        </div>
        {p.car_kind === 'race' && (
          <Note>GT99 accepts factory racers and cars with Racing Modification fitted. For conversions only, set Car class to Any and Tuning to Racing Modification Required.</Note>
        )}
        {p.tires_exact && (
          <p className="hint">
            Exact player fitment at entry. Set Tyre cap to Any. Choose rival tyres separately under Opponents.
          </p>
        )}
        {rm && (
          <Note>
            <strong>Racing Modification Required · player only</strong>
            <br />
            Fit Stage 3 Weight Reduction and Racing Modification in GT Auto. Only supported GT1 and GT2
            road bases qualify. Keep Car class at Any. Factory racers and unconverted cars are excluded.
            Set opponent conversions separately under Opponents.
          </Note>
        )}
        <Note>
          <strong>
            {known.toLocaleString()} catalogue candidate{known === 1 ? '' : 's'} ·{' '}
            {missing.toLocaleString()} unknown
          </strong>
          <br />
          {rm
            ? 'Base models only. This count ignores PS, weight and installed upgrades. GT99 checks the conversion and fitted limits at entry.'
            : 'Approximation using nominal PS, mass, length, year, country, drive and explicit IDs. Class, aspiration, tags, tyres and tuning aren’t counted. The game checks fitted values at entry.'}
        </Note>
      </Box>
      <Box title="Player car list" icon={<CarFront />}>
        <CarList
          items={list('cars')}
          edit={() => pick({ kind: 'allow' })}
          clear={() => rule('cars', [])}
        />
        <p className="hint">Optional exact IDs. Rival pins never change this list.</p>
      </Box>
      <Box title="Origin and themes" icon={<ListFilter />}>
        {(['countries', 'tags', 'not_tags'] as const).map((k) => (
          <details key={k} open={k === 'countries'}>
            <summary>
              {{ countries: 'Countries', tags: 'Include themes', not_tags: 'Exclude themes' }[k]} ·{' '}
              {list(k).length || 'Any'}
            </summary>
            <div className="chips">
              {(k === 'countries' ? lib.countries : lib.tags).map((x) => (
                <button
                  key={x}
                  aria-pressed={list(k).includes(x)}
                  onClick={() => rule(k, toggle(list(k), x))}
                >
                  {x}
                </button>
              ))}
            </div>
          </details>
        ))}
      </Box>
    </>
  )
}
export function Rivals({ race: r, change, pick, grid, legal, error, reviews }: Props) {
  const a = r.ai,
    override = a.override
  const edit = (delta: Partial<AI>) => change({ ai: { ...a, ...delta } })
  const starters = r.grid ?? 6
  const rivals = starters - 1
  const distinct = new Set(grid?.map((k) => k.car)).size
  function resize(size: number) {
    if (!override) return change({ grid: size })
    const slots = a.slots!
    const removed = slots.flatMap((kit, i) => (kit && i >= size - 1 ? [i + 1] : []))
    if (
      removed.length &&
      !confirm(
        'Reducing to ' +
          size +
          ' starters removes pinned rival slots ' +
          removed.join(', ') +
          '. Continue?',
      )
    )
      return
    change({
      grid: size,
      ai: { ...a, slots: Array.from({ length: size - 1 }, (_, i) => slots[i] ?? null) },
    })
  }
  function slot(i: number, key: string | null) {
    const slots = [...a.slots!]
    slots[i] = key
    edit({ slots })
  }
  return (
    <>
      <Box title="Opponent selection" icon={<Users />}>
        <Select
          label="Grid size"
          v={String(starters)}
          opts={lib.gridSizes.map((n) => [String(n), n + ' starters · player + ' + (n - 1) + ' rivals'])}
          on={(s) => resize(Number(s))}
        />
        <p className="hint">Keep Debug Grid on Standard. Prize money covers places 1–6.</p>
        <label className="check toggle">
          <input
            type="checkbox"
            checked={override}
            onChange={() => {
              if (!override || confirm('Switch to vanilla AI and remove the custom settings and pins?'))
                change({ ai: override ? { override: false } : autoAI(starters) })
            }}
          />
          Override vanilla AI tuning <Help text="Choose measured rival builds instead of the game’s automatic field. Player entry rules stay independent. Turning this off clears pins." />
        </label>
        {r.player.tuning === 'racing_modification' && (
          <Note>
            {a.rm_fitted
              ? 'Both player and rivals require Racing Modification.'
              : 'The player requires Racing Modification. Rival class is independent.'}
          </Note>
        )}
        {!override ? (
          <p className="hint">
            The game chooses the field. Front and rear tyres are unknown until race setup.
            Enable the override to preview kits, set tyres or pin rivals.
          </p>
        ) : (
          <>
            <Select
              label="Opponent class"
              v={a.rm_fitted ? 'rm' : a.rival_class ?? 'all'}
              opts={[
                ['all', 'All base cars (default)'],
                ['road', 'Road only'],
                ['race', 'Racing (factory + fitted RM)'],
                ['factory', 'Factory race cars only'],
                ['rm', 'Racing Modification only'],
              ]}
              on={(v) => edit({
                rival_class: v === 'all' || v === 'rm' ? undefined : v as AI['rival_class'],
                rm_fitted: v === 'rm' || undefined,
                rm_source: v==='rm'?rmDefault:undefined,
                rm_base_only: undefined,
              })}
            />
            {a.rm_fitted && (
              <Select
                label="RM sources"
                v={a.rm_source ?? rmDefault}
                opts={rmChoices}
                on={(v) => edit({ rm_source: v as AI['rm_source'] })}
              />
            )}
            <p className="hint">
              {a.rm_fitted
                ? 'Measured Stage 3 conversions, including tuned builds. ' + (rmChoices.length > 1 ? 'Mixed allows both games. Pin a car from each to guarantee both. ' : '') + 'Clear incompatible pins, car IDs or the sports tyre requirement. Allow duplicates if the field is too small.'
                : a.rival_class === 'race'
                  ? 'Factory racers and installed fitted conversions compete for the closest fit. Pin one of each to guarantee a mix.'
                  : a.rival_class === 'factory'
                    ? 'Only base cars in the GT99 Racing class. This includes some rally models and excludes RM conversions.'
                    : a.rival_class === 'road'
                      ? 'Road-class cars without RM. Engine tuning and weight reduction are allowed.'
                      : 'All original body types, including race and rally cars. No RM conversions.'}
              {' '}Player rules stay separate. Changing class keeps pins and selected IDs for review.
            </p>
            <BodyChoice label="Opponent body style" value={a} set={edit} reviews={reviews} />
            <Select
              label="Opponent limits"
              v={a.ps && a.kg ? 'both' : a.ps ? 'ps' : 'kg'}
              opts={[
                ['both', 'Power and weight'],
                ['ps', 'Power only · kg unrestricted'],
                ['kg', 'Weight only · PS unrestricted'],
              ]}
              on={(mode) => {
                const defaults = autoAI(starters)
                const ps = mode === 'kg' ? undefined : a.ps ?? defaults.ps
                const kg = mode === 'ps' ? undefined : a.kg ?? defaults.kg
                edit({ ps, kg, target: {
                  ps: ps && (a.target?.ps ?? defaults.target!.ps),
                  kg: kg && (a.target?.kg ?? defaults.target!.kg),
                } })
              }}
            />
            <div className="matrix">
              {(['ps', 'kg'] as const).filter(u => a[u]).map((u) => (
                <div key={u} className="triples">
                  {['Minimum', 'Preferred', 'Maximum'].map((s, i) => (
                    <Num
                      key={s}
                      label={s + ' ' + (u === 'ps' ? 'PS' : 'kg')}
                      v={i === 1 ? a.target![u] : a[u]![i / 2]}
                      on={(v) => {
                        if (i === 1) edit({ target: { ...a.target!, [u]: v } })
                        else {
                          const b = [...a[u]!]
                          b[i / 2] = v
                          edit({ [u]: b })
                        }
                      }}
                    />
                  ))}
                </div>
              ))}
            </div>
            <Select
              label="Tyres for all opponents"
              any="Keep each kit’s tyres"
              opts={Object.entries(lib.compounds)}
              v={a.tires_exact}
              on={(v) => edit({ tires_exact: v || undefined })}
            />
            <p className="hint">
              {a.tires_exact
                ? 'Applies to both axles, including pins. Replaces the tyre part and its grip and wear modifiers. Power and weight limits stay in force.'
                : 'Each measured kit retains its own parts. The sports filter below narrows the kit list.'}
            </p>
            <label className="check">
              <input
                type="checkbox"
                checked={!!a.tires_max}
                onChange={(e) => edit({ tires_max: e.target.checked ? 'sports' : undefined })}
              />
              Require a verified sports tyre kit (TSP)
            </label>
            <label className="check">
              <input
                type="checkbox"
                checked={a.allow_duplicates === true}
                onChange={(e) => edit({ allow_duplicates: e.target.checked || undefined })}
              />
              Allow duplicate opponents <Help text="Allow repeated models when there are too few distinct cars. Automatic picks favour the least represented eligible cars. All limits still apply." />
            </label>
            <p className="hint">
              {a.allow_duplicates
                ? 'Pins may repeat. Automatic slots use the least represented legal cars first, then the closest kit to the target. Repeats cycle through verified native paints when available. All limits still apply.'
                : 'Every rival must have a different car ID. Pins reserve their cars first.'}
            </p>
            {!a.rm_fitted && !a.rival_class && (
              <>
                <label className="check">
                  <input
                    type="checkbox"
                    checked={!!a.rm_base_only}
                    onChange={(e) => edit({ rm_base_only: e.target.checked || undefined })}
                  />
                  Limit AI to RM-capable road models
                </label>
                <p className="hint">
                  Model filter only. Rivals keep their listed parts and do not receive Racing
                  Modification.
                </p>
              </>
            )}
            <h4>AI car list</h4>
            <CarList
              items={a.cars || []}
              edit={() => pick({ kind: 'ai' })}
              clear={() => edit({ cars: undefined })}
            />
            <p className="hint">
              Hard limits include both endpoints. Preferred PS and kg guide automatic selection. GT3 opponents use verified race mass. The player garage can show a lower weight.
            </p>
          </>
        )}
      </Box>
      {override && (
        <Box
          title="Starting grid"
          icon={<Flag />}
          action={
            <button
              disabled={!a.slots?.some(Boolean)}
              onClick={() => edit({ slots: Array(rivals).fill(null) })}
            >
              Clear pins
            </button>
          }
        >
          <GridControls ai={a} size={starters} apply={(ai)=>change({ai})}/>
          {error && <Note err>{error}</Note>}
          <p className="hint">
            {new Set(legal.map((x) => kitMap.get(x)?.car)).size} eligible cars for {rivals} rivals ·{' '}
            {legal.length} measured kits. Select a different kit to change the field.
          </p>
          {grid && a.rival_class === 'race' && (
            <Note>{grid.filter(k => !k.rm_fitted).length} factory racers · {grid.filter(k => k.rm_fitted).length} fitted RM</Note>
          )}
          {grid && a.allow_duplicates && (
            <Note>
              {distinct} distinct car IDs · {grid.length - distinct} repeat slots · all within AI limits
            </Note>
          )}
          {a.slots!.map((key, i) => {
            const resolved = grid?.[i]
            const k = resolved ?? (key ? kitMap.get(key) : undefined)
            const checking = !grid && !error
            const bad =
              !checking &&
              key &&
              (!legal.includes(key) ||
                (!a.allow_duplicates &&
                  a.slots!.some((other, j) => j !== i && other && kitMap.get(other)?.car === k?.car)))
            return (
              <div className={'rival ' + (bad ? 'invalid' : '')} key={i}>
                <div className="row">
                  <span className="number">{i + 1}</span>
                  <div className="grow">
                    <strong>{k ? carName(k.car) : key || 'Automatic slot'}</strong>
                    <small>
                      {key ? 'Pinned' : 'Automatic'}
                      {k ? ' · ' + k.ps + ' PS / ' + k.kg + ' kg' : ''}
                      {k && ' · ' + k.car.slice(0, 3).toUpperCase() + ' · ' + rivalLabel(k) + (a.body_v1 ? ' · '+a.body_v1 : '') + (k.measured?' · tuned':' · existing kit')}
                      {k?.aero && ' · Aero ' + k.aero.join('/')}
                      {bad ? ' · Outside rules or duplicate' : ''}
                      {k && grid?.slice(0, i).some((row) => row.car === k.car) ? ' · Repeat' : ''}
                    </small>
                    {resolved?.front && resolved.rear && (
                      <small className="axles">
                        Front · {lib.compounds[resolved.front]} / Rear · {lib.compounds[resolved.rear]}
                      </small>
                    )}
                    {k && (
                      <small>
                        From target{' '}
                        {(['ps', 'kg'] as const)
                          .filter(u => a[u])
                          .map((u) => {
                            const d = k[u] - a.target![u]!
                            return (d > 0 ? '+' : '') + d + ' ' + (u === 'ps' ? 'PS' : 'kg')
                          })
                          .join(' / ')}
                      </small>
                    )}
                  </div>
                  {!key && resolved && <button onClick={()=>slot(i,resolved.id)} title={'Pin resolved slot '+(i+1)}>Pin this</button>}
                  {key && (
                    <button
                      title={'Unpin rival ' + (i + 1)}
                      className="flat"
                      onClick={() => slot(i, null)}
                    >
                      Unpin
                    </button>
                  )}
                  <button
                    disabled={checking}
                    aria-label={'Choose rival ' + (i + 1)}
                    onClick={() => pick({ kind: 'kit', slot: i })}
                  >
                    <Pin />
                    {key ? 'Change' : 'Pin kit'}
                  </button>
                </div>
                {k && (
                  <details>
                    <summary>
                      {k.parts.length+' ordered parts'+(k.rm_fitted?' + Racing Modification':'')}{' '}
                      · {k.id}
                    </summary>
                    <ol>
                      {k.parts.map((x, n) => (
                        <li key={n}>
                          <code>{x}</code>
                        </li>
                      ))}
                      {k.rm_fitted && (
                        <li>
                          Racing Modification · <code>{k.body}</code>
                        </li>
                      )}
                    </ol>
                  </details>
                )}
              </div>
            )
          })}
          <p className="hint">
            PS and kg use measured fitted values. Settings are deterministic. Garage import is planned
            separately.
          </p>
        </Box>
      )}
    </>
  )
}
export function Rewards({ race: r, change, pick }: Props) {
  return (
    <>
      <Box title="Place payouts" icon={<Trophy />}>
        <p className="hint">Credits per race, up to 500,000 per place.</p>
        <div className="triples">
          {r.pays.map((v, i) => (
            <Num
              key={i}
              label={['1st', '2nd', '3rd', '4th', '5th', '6th'][i] + ' place'}
              v={v}
              min={0}
              max={500000}
              on={(n) => change({ pays: r.pays.map((x, j) => (i === j ? n : x)) })}
            />
          ))}
        </div>
        {r.rounds.length > 1 && (
          <div className="spaced">
            <Num
              label="Championship title bonus"
              max={500000}
              v={r.bonus}
              on={(bonus) => change({ bonus })}
            />
          </div>
        )}
      </Box>
      <Box title="Victory reward" icon={<CarFront />}>
        <Select
          label="Prize car"
          v={r.prize === null ? 'none' : 'car'}
          opts={[
            ['none', 'No prize car'],
            ['car', 'Award a car'],
          ]}
          on={(v) => {
            if (v === 'none') change({ prize: null })
            else if (r.prize === null) pick({ kind: 'prize' })
          }}
        />
        {r.prize !== null && (
          <button className="pickBtn" onClick={() => pick({ kind: 'prize' })}>
            {carName(r.prize)}
            <span className="grow" />
            <code>{r.prize}</code>
            <ChevronDown />
          </button>
        )}
        <Select
          label="Graded part tier"
          v={String(r.part_tier ?? (r.prize === null ? 'none' : 0))}
          opts={[
            ...(r.prize === null ? [['none', 'None · credits only'] as [string, string]] : []),
            ...licenceNames.map(
              (name, i) => [String(i), name + ' licence · ' + grade(i)] as [string, string],
            ),
          ]}
          on={(v) => change({ part_tier: v === 'none' ? undefined : Number(v) })}
        />
        <Note>
          {r.prize !== null
            ? 'The car is the main prize. The selected tier controls possible bonus parts.'
            : r.part_tier === undefined
              ? 'Credits only. No car or graded part.'
              : 'First win: a ' + grade(r.part_tier) + ' part. Later wins use the game’s bonus rules.'}
        </Note>
        <p className="hint">
          The game selects the part. The licence tier sets the grade, without adding a player licence
          requirement. This never changes AI strength or rival tuning.
        </p>
      </Box>
    </>
  )
}

