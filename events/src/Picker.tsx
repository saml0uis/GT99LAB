import { useState, useMemo } from 'react'
import { Search, Tags, X } from 'lucide-react'
import {
  lib,
  kitMap,
  measured,
  converted,
  carMap,
  carName,
  rivalLabel, catalogueStyle, matchesStyle, inBody,
  km,
  source,
  sources, rmDefault,
  money,
  toggle,
  type Review,
  type Pick,
  type Car,
  type Race,
} from './model'
import { Dialog, Num, Select, Text } from './shared'
type Props = {
  pick: Pick
  race?: Race
  reviews: Record<string, Review>
  review: (id: string, r?: Review) => void
  close: () => void
  apply: (ids: string[]) => void
  legal: string[]
}
function cmp(val: number | null, min?: number, max?: number) {
  return (
    (min === undefined && max === undefined) ||
    (val != null && !(min != null && val < min) && !(max != null && val > max))
  )
}
function match(c: Car, q: string) {
  return [c.car_id, c.name, c.maker, c.model, c.variant, c.year].join(' ').toLowerCase().includes(q)
}
function SearchBox({ s, on, placeholder }: { s: string; on: (v: string) => void; placeholder: string }) {
  return (
    <div className="search">
      <Search />
      <input
        aria-label="Search catalogue"
        autoFocus
        placeholder={placeholder}
        value={s}
        onChange={(e) => on(e.target.value)}
      />
      {s && (
        <button title="Clear search" className="icon" onClick={() => on('')}>
          <X />
        </button>
      )}
    </div>
  )
}
function show(x: string | number | undefined | null, unit = '') {
  return x == null || x === '' ? 'Unknown' : String(x) + unit
}
export function Picker({ pick, race, reviews, review, close, apply, legal }: Props) {
  const { kind } = pick,
    multi = kind === 'allow' || kind === 'ai',
    libOnly = pick.slot === undefined && (kind === 'track' || kind === 'car')
  const [q, setQ] = useState(''),
    [src, setSrc] = useState(''),
    [maker, setMaker] = useState(''),
    [country, setCountry] = useState(''),
    [drive, setDrive] = useState(''),
    [body, setBody] = useState('')
  const [filters, setFilters] = useState<Record<string, number | undefined>>({}),
    [limit, setLimit] = useState(80),
    [only, setOnly] = useState(false),
    [more, setMore] = useState(false)
  const [selected, setSelected] = useState<string[]>(
    kind === 'allow' ? (race?.player.cars as string[]) || [] : kind === 'ai' ? race?.ai.cars || [] : [],
  )
  const [focus, setFocus] = useState(''),
    [allKits, setAllKits] = useState(false)
  const text = q.toLowerCase().trim()
  const makerOptions = useMemo(
    () => Array.from(new Set(lib.cars.map((c) => c.maker || '').filter(Boolean))).sort(),
    [],
  )
  const countryOptions = useMemo(
    () =>
      Array.from(
        new Set(lib.cars.map((c) => c.maker_country?.toUpperCase() || '').filter(Boolean)),
      ).sort(),
    [],
  )
  const tracks = lib.tracks.filter(
    (t) => (!src || t.id.startsWith(src + '-')) && (t.id + ' ' + t.name).toLowerCase().includes(text),
  )
  const pinned = race?.ai.allow_duplicates ? [] : race?.ai.slots?.filter((_, i) => i !== pick.slot)
  const used = new Set((pinned??[]).map(id=>id?kitMap.get(id)?.car:undefined))
  const accepted=new Set(kind==='kit'?legal:[])
  const kits = kind!=='kit'?[]:lib.kits.filter(
    (k) =>
      (!src || k.car.startsWith(src + '-')) &&
      (allKits || (accepted.has(k.id) && !used.has(k.car))) &&
      (!text || match(carMap.get(k.car)!, text) ||
        k.id.includes(text) ||
        k.parts.join(' ').toLowerCase().includes(text)),
  )
  const tag = (c: Car) => (reviews[c.car_id]?.sha256 === c.sha256 ? reviews[c.car_id] : undefined)
  const restrictRM =
    (kind === 'allow' && race?.player.tuning === 'racing_modification') ||
    (kind === 'ai' && race?.ai.rm_base_only)
  const rows = lib.cars.filter(
    (c) =>
      (!restrictRM || c.rm_body || selected.includes(c.car_id)) &&
      (kind !== 'ai' ||
        (race?.ai.rm_fitted
          ? converted.has(c.car_id) &&
            (race.ai.rm_source === 'mixed' || c.car_id.startsWith((race.ai.rm_source ?? rmDefault) + '-'))
          : race?.ai.rival_class === 'race'
            ? converted.has(c.car_id) || (measured.has(c.car_id) && c.rival_class === 'factory')
            : measured.has(c.car_id) && (!race?.ai.rival_class || c.rival_class === race.ai.rival_class)) ||
        selected.includes(c.car_id)) &&
      (!only || selected.includes(c.car_id)) &&
      (!src || src === c.source) &&
      (!maker || c.maker === maker) &&
      (!drive || c.drive === drive) &&
      (!country || c.maker_country?.toUpperCase() === country) &&
      (!body || (body==='Unknown' || !!c.inference) && matchesStyle(body,catalogueStyle(c,reviews))) &&
      (inBody(c,kind==='ai'?race?.ai:kind==='allow'?race?.player:undefined) || selected.includes(c.car_id)) &&
      cmp(c.year, filters.y1, filters.y2) &&
      cmp(c.rated_ps, filters.p1, filters.p2) &&
      cmp(c.mass_kg, filters.w1, filters.w2) &&
      match(c, text),
  )
  const count = kind === 'track' ? tracks.length : kind === 'kit' ? kits.length : rows.length
  const current = rows.find((c) => c.car_id === focus) || rows[0]
  const titles = {
    track: libOnly ? 'Track catalogue' : 'Choose track',
    car: 'Car catalogue',
    prize: 'Choose prize car',
    kit: 'Pin rival ' + ((pick.slot ?? 0) + 1),
    allow: 'Player car list',
    ai: 'Eligible rival cars',
  }
  const srcOptions = (
    kind === 'track' || kind === 'kit' ? sources.filter((s) => s !== 'gt2-A-Spec') : sources
  ).map((s) => [s, source(s)] as [string, string])
  function clickCar(c: Car) {
    setFocus(c.car_id)
    if (multi) setSelected(toggle(selected, c.car_id))
  }
  function reset() {
    setQ('')
    setSrc('')
    setMaker('')
    setDrive('')
    setCountry('')
    setBody('')
    setOnly(false)
    setFilters({})
    setAllKits(false)
    setFocus('')
  }
  const carTable = !['track', 'kit'].includes(kind)
  return (
    <Dialog
      wide
      title={titles[kind]}
      close={close}
      subtitle={
        kind === 'kit'
          ? 'Measured setups only. Pick a legal kit to lock this slot.'
          : kind === 'track'
            ? 'Installed OVol courses. Distances are rounded.'
            : kind === 'ai' && race?.ai.rm_fitted
              ? 'Measured conversions from the selected RM sources, plus existing picks. Clear incompatible picks before applying.'
              : restrictRM
                ? 'Supported GT1/GT2 road models plus existing picks. Clear incompatible IDs before applying. This list does not fit parts.'
                : kind === 'ai'
                  ? 'Measured models in the selected class plus existing picks. Remove incompatible picks before calculating.'
                  : 'Nominal power and catalogue mass. Blank values are unknown.'
      }
      footer={
        <>
          <span className="muted">
            {count.toLocaleString()} results{multi ? ' · ' + selected.length + ' selected' : ''}
          </span>
          <span className="grow" />
          {multi && (
            <>
              <button onClick={() => setSelected([])}>Clear list</button>
              <button
                onClick={() => setSelected([...new Set([...selected, ...rows.map((c) => c.car_id)])])}
                disabled={!rows.length}
              >
                Include filtered
              </button>
            </>
          )}
          <button onClick={close}>{libOnly ? 'Done' : 'Cancel'}</button>
          {multi && (
            <button className="primary" onClick={() => apply(selected)}>
              {selected.length
                ? 'Use ' + selected.length + (selected.length === 1 ? ' car' : ' cars')
                : 'Allow any car'}
            </button>
          )}
          {kind === 'prize' && (
            <button disabled={!current} className="primary" onClick={() => apply([current.car_id])}>
              Use prize car
            </button>
          )}
        </>
      }
    >
      <div className="catalogHead">
        <SearchBox
          s={q}
          on={setQ}
          placeholder={
            kind === 'track'
              ? 'Find by track name or ID'
              : kind === 'kit'
                ? 'Find car, kit or part code'
                : 'Find a car, model, year or ID'
          }
        />
        <Select label="Source" any="All games" opts={srcOptions} v={src} on={setSrc} />
        {carTable && (
          <>
            <Select label="Manufacturer" any="All makes" opts={makerOptions} v={maker} on={setMaker} />
            <Select
              label="Filter body style"
              any="All styles"
              opts={['Unknown', ...lib.bodies, 'Open top']}
              v={body}
              on={setBody}
            />
            <button onClick={() => setMore(!more)}>{more ? 'Fewer filters' : 'More filters'}</button>
          </>
        )}
        <button className="flat" onClick={reset}>
          Reset
        </button>
      </div>
      {more && (
        <div className="filterrow">
          <Select label="Country" any="Any" opts={countryOptions} v={country} on={setCountry} />
          <Select
            label="Drive"
            any="Any"
            opts={['FF', 'FR', 'MR', 'RR', '4WD']}
            v={drive}
            on={setDrive}
          />
          {['Year min', 'Year max', 'PS min', 'PS max', 'kg min', 'kg max'].map((label, i) => {
            const key = ['y1', 'y2', 'p1', 'p2', 'w1', 'w2'][i]
            return (
              <Num
                key={label}
                label={label}
                optional
                v={filters[key]}
                on={(v) => setFilters({ ...filters, [key]: v })}
              />
            )
          })}
        </div>
      )}
      {multi && (
        <label className="check">
          <input type="checkbox" checked={only} onChange={(e) => setOnly(e.target.checked)} />
          Selected only
        </label>
      )}
      {kind === 'kit' && (
        <label className="check">
          <input type="checkbox" checked={allKits} onChange={(e) => setAllKits(e.target.checked)} />
          Show unavailable kits
        </label>
      )}
      <div className={'catalog ' + (carTable ? 'withaside' : '')}>
        <div className="scroll">
          {kind === 'track' ? (
            <table>
              <thead>
                <tr>
                  <th>Course</th>
                  <th>Source</th>
                  <th>Distance</th>
                  <th>Track ID</th>
                  {!libOnly && <th />}
                </tr>
              </thead>
              <tbody>
                {tracks.slice(0, limit).map((t) => (
                  <tr key={t.id}>
                    <td>
                      <strong>{t.name}</strong>
                    </td>
                    <td>{source(t.id.slice(0, 3))}</td>
                    <td>{km(t.meters)}</td>
                    <td>
                      <code>{t.id}</code>
                    </td>
                    {!libOnly && (
                      <td>
                        <button onClick={() => apply([t.id])}>Choose</button>
                      </td>
                    )}
                  </tr>
                ))}
              </tbody>
            </table>
          ) : kind === 'kit' ? (
            <table>
              <thead>
                <tr>
                  <th>Car / kit</th>
                  <th>Fitted</th>
                  <th>Ordered parts</th>
                  <th />
                </tr>
              </thead>
              <tbody>
                {kits.slice(0, limit).map((k) => (
                  <tr key={k.id}>
                    <td>
                      <strong>
                        {carName(k.car)}
                        {' · ' + rivalLabel(k)}
                      </strong>
                      <small>{k.id}{k.measured?' · tuned · Racing Hard':''}</small>
                    </td>
                    <td>
                      {k.ps} PS<small>{k.kg} kg</small>
                    </td>
                    <td>
                      <details>
                        <summary>{k.parts.length + ' parts'+(k.rm_fitted?' + RM':'')}</summary>
                        {k.body && <small>{k.body}</small>}
                        {k.parts.map((x) => (
                          <small key={x}>{x}</small>
                        ))}
                      </details>
                    </td>
                    <td>
                      <button
                        disabled={!accepted.has(k.id) || used.has(k.car)}
                        onClick={() => apply([k.id])}
                      >
                        {used.has(k.car)
                          ? 'Already pinned'
                          : accepted.has(k.id)
                            ? 'Pin kit'
                            : 'Outside limits'}
                      </button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          ) : (
            <table>
              <thead>
                <tr>
                  {multi && <th />}
                  <th>Car / ID</th>
                  <th>Game</th>
                  <th>Year</th>
                  <th>PS</th>
                  <th>kg</th>
                  <th>Body style</th>
                </tr>
              </thead>
              <tbody>
                {rows.slice(0, limit).map((c) => (
                  <tr
                    key={c.car_id}
                    className={c === current ? 'active' : ''}
                    onClick={() => clickCar(c)}
                  >
                    {multi && (
                      <td>
                        <input
                          aria-label={'Include ' + c.car_id}
                          type="checkbox"
                          checked={selected.includes(c.car_id)}
                          onClick={(e) => e.stopPropagation()}
                          onChange={() => clickCar(c)}
                        />
                      </td>
                    )}
                    <td>
                      <button
                        className="textbtn"
                        onClick={(e) => {
                          e.stopPropagation()
                          setFocus(c.car_id)
                        }}
                      >
                        {c.name}
                      </button>
                      <small>{c.car_id}</small>
                    </td>
                    <td>{source(c.source)}</td>
                    <td>{c.year ?? '—'}</td>
                    <td>{c.rated_ps == null ? '—' : Math.round(c.rated_ps)}</td>
                    <td>{c.mass_kg ?? '—'}</td>
                    <td>{catalogueStyle(c,reviews)}
                      <small>{tag(c)?'Reviewed':c.correction?'Override':c.inference?.style?'Inferred · '+c.inference.confidence:'Unknown'}</small></td>
                  </tr>
                ))}
              </tbody>
            </table>
          )}
          {!count && <p className="empty">No matches. Broaden the filters.</p>}
          {count > limit && (
            <button className="more" onClick={() => setLimit(limit + 120)}>
              Show more
            </button>
          )}
        </div>
        {carTable && current && (
          <aside className="carInfo">
            <h3>{current.name}</h3>
            <code>{current.car_id}</code>
            <p>
              {[current.maker, current.model, current.variant].filter(Boolean).join(' · ') ||
                'Unknown model'}
            </p>
            <dl>
              {[
                [
                  'Year / country',
                  show(current.year) + ' / ' + show(current.maker_country?.toUpperCase()),
                ],
                ['Drive', show(current.drive)],
                ['Engine', show(current.displacement_cc, ' cc')],
                ['Aspiration¹', show(current.aspiration)],
                ['Length', show(current.length_mm, ' mm')],
                ['Width', show(current.width_mm, ' mm')],
                ['Height', show(current.height_mm, ' mm')],
                [
                  'RM option',
                  current.rm_body
                    ? current.rm_body + ' · ' + money(current.rm_fee!)
                    : 'Unverified or unavailable',
                ],
                ['AI base¹', show(current.stock_ps, ' PS') + ' / ' + show(current.stock_kg, ' kg')],
                [
                  'Source price',
                  current.price_credits == null ? 'Unknown' : money(current.price_credits),
                ],
              ].map(([k, v]) => (
                <div key={k}>
                  <dt>{k}</dt>
                  <dd>{v}</dd>
                </div>
              ))}
            </dl>
            <small>¹ Mixed-field evaluator. GT3 base weights differ from garage values.</small>
            <p>{current.inference ? <>
              <strong>{current.inference.style || 'Unknown'}</strong> · {current.inference.style?'inferred · '+current.inference.confidence:'needs review'}
              <br/>{current.inference.evidence}
              {current.correction && <><br/>File override · {current.correction.body} · {current.correction.note}</>}
            </> : 'Outside the supported body catalogue. Excluded from event style filters.'}</p>
            <h4>
              <Tags /> Local classification
            </h4>
            <Select
              label="Body style"
              v={tag(current)?.body}
              any="Use catalogue"
              opts={['Unknown', ...lib.bodies]}
              on={(v) =>
                review(
                  current.car_id,
                  v ? { body: v, note: tag(current)?.note || '', sha256: current.sha256 } : undefined,
                )
              }
            />
            {tag(current) && (
              <Text
                label="Review note"
                max={300}
                v={tag(current)!.note}
                on={(v) => review(current.car_id, { ...tag(current)!, note: v })}
              />
            )}
            <p>Unverified hints · {current.body_hints?.join(', ') || 'none'}</p>
            <p>
              Theme tags ·{' '}
              {[...(current.derived_tags || []), ...(current.hand_tags || [])].join(', ') || 'unknown'}
            </p>
            <small>
              Save to keep local reviews. New style filters include corrections. For existing filters choose Apply local classifications to refresh their saved IDs.
            </small>
          </aside>
        )}
      </div>
    </Dialog>
  )
}
