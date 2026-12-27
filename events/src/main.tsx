import { useEffect, useState, useRef } from 'react'
import { createRoot } from 'react-dom/client'
import {
  Flag,
  Layers3,
  FolderOpen,
  ArrowUpRight,
  Download,
  Save,
  Plus,
  ChevronRight,
  CarFront,
  Route,
  Copy,
  Trash2,
  Gamepad2,
  Settings2,
  Users,
  Trophy,
  ShieldCheck,
  Check,
  FileJson,
  Upload,
  LockKeyhole,
  ChevronDown,
  FilePlus2,
} from 'lucide-react'
import {
  api,
  init,
  lib,
  id,
  freshPack,
  freshRace,
  download,
  toggle,
  arraySwap,
  carName,
  rewardText,
  money,
  km,
  trackMap,
  kitMap,
  type Pick,
  type Pack,
  type Race,
  type Workspace,
  type Report,
  type Artifact,
  type Review,
  type Kit,
} from './model'
import { CheckState, Dialog, Text, Field, Note, Move, Select } from './shared'
import { Setup, Eligibility, Rivals, Rewards } from './sections'
import { Picker } from './Picker'
import { PhysicsSettings } from './RaceSettings'
import './style.css'
const inherited = { physics: 'inherit', 'league-physics': 'inherit' }
const tabs = ['Race setup', 'Eligibility', 'Opponents', 'Rewards']
const views = [Setup, Eligibility, Rivals, Rewards]
type Modal = 'packs' | 'new' | 'export' | 'event' | 'preview' | null
function clonePack(input: Pack) {
  const p = structuredClone(input)
  p.id = id('pack-')
  p.name = p.name.slice(0, 19).trimEnd() + ' copy'
  const ids = new Map(p.events.map((e) => [e.id, id('gtl-event-custom-')]))
  for (const e of p.events) {
    e.id = ids.get(e.id)!
    if (e.requires_win) e.requires_win = ids.get(e.requires_win) || e.requires_win
  }
  return p
}
function Preview({ r, pack, grid, go }: { r: Race; pack: Pack; grid?: Kit[]; go: (i: number) => void }) {
  const t = trackMap.get(r.rounds[0]?.track)
  const n = r.rounds.length
  const distance = r.rounds.reduce((sum, x) => sum + (trackMap.get(x.track)?.meters || 0) * x.laps, 0)
  const rules = r.player
  const limits = [
    rules.tuning === 'racing_modification' && 'RM required (player)',
    rules.car_kind,
    rules.body_v1,
    rules.drivetrain,
    rules.power_min && '≥ ' + rules.power_min + ' PS',
    rules.power_max && '≤ ' + rules.power_max + ' PS',
    rules.weight_min_kg && '≥ ' + rules.weight_min_kg + ' kg',
    rules.weight_max_kg && '≤ ' + rules.weight_max_kg + ' kg',
    rules.tires_max && rules.tires_max + ' tyre cap',
    rules.tires_exact && lib.compounds[String(rules.tires_exact)] + ' · both axles',
  ].filter(Boolean)
  return (
    <aside className="preview">
      <div className="eventcard">
        <div className="chequers" />
        <div className="row">
          <span className="eventNo">
            <Flag />
            {n > 1 ? 'Championship' : 'Single race'}
          </span>
          <span className="grow" />
          <em>
            GT99<span>LAB</span>
          </em>
        </div>
        <div className="cardname">{r.name || 'Untitled'}</div>
        <div className="subline">
          {n > 1
            ? n + ' rounds'
            : t?.name + ' · ' + r.rounds[0]?.laps + ' lap' + (r.rounds[0]?.laps === 1 ? '' : 's')}
        </div>
      </div>
      <section className="box info">
        <h3>Event summary</h3>
        <dl>
          <div>
            <dt>Distance</dt>
            <dd>{r.rounds.every((x) => trackMap.get(x.track)?.meters) ? km(distance) : 'Unknown'}</dd>
          </div>
          <div>
            <dt>Grid</dt>
            <dd>{r.grid ?? 6} cars</dd>
          </div>
          <div>
            <dt>Win payout</dt>
            <dd>
              {money(r.pays[0])}
              {n > 1 ? ' / race' : ''}
            </dd>
          </div>
          {n > 1 && (
            <div>
              <dt>Title bonus</dt>
              <dd>{money(r.bonus || 0)}</dd>
            </div>
          )}
          <div>
            <dt>Prize</dt>
            <dd>{rewardText(r)}</dd>
          </div>
        </dl>
        <button className="sectionlink" onClick={() => go(1)}>
          Player entry
          <ChevronRight />
        </button>
        <p>
          {Array.isArray(rules.cars)
            ? rules.cars.length === 1
              ? carName(rules.cars[0] as string)
              : rules.cars.length + ' listed cars'
            : Object.values(rules).some((x) => x !== undefined)
              ? rules.body_v1 ? 'Body style filter' : 'No car list'
              : 'Open entry'}
        </p>
        {limits.length > 0 && (
          <div className="chips">
            {limits.map((x, i) => (
              <span key={i}>{x}</span>
            ))}
          </div>
        )}
        {r.requires_win && (
          <small>
            <LockKeyhole />
            Win {pack.events.find((x) => x.id === r.requires_win)?.name || 'missing event'} first
          </small>
        )}
        <button className="sectionlink" onClick={() => go(2)}>
          Opponents
          <ChevronRight />
        </button>
        <p>
          {!r.ai.override
            ? 'Vanilla AI'
            : !grid
              ? 'Waiting for a legal grid'
              : (r.ai.slots?.filter(Boolean).length || 0) +
                ' pinned · ' +
                (r.ai.slots?.filter((x) => !x).length || 0) +
                ' automatic' +
                (r.ai.rm_fitted ? ' · RM fitted' : r.ai.rival_class === 'race' ? ' · Racing' : r.ai.rival_class === 'factory' ? ' · Factory' : r.ai.rival_class === 'road' ? ' · Road' : '')}
        </p>
        {r.ai.allow_duplicates && grid && (
          <small>
            {new Set(grid.map((k) => k.car)).size} distinct ·{' '}
            {grid.length - new Set(grid.map((k) => k.car)).size} repeat slots
          </small>
        )}
        {r.ai.override && grid?.length === (r.grid ?? 6) - 1 && (
          <div className="chips">
            {(['ps', 'kg'] as const).map((u) => {
              const values = grid.map((k) => k[u])
              return (
                <span key={u}>
                  {Math.min(...values)}–{Math.max(...values)} {u === 'ps' ? 'PS' : 'kg'}
                </span>
              )
            })}
          </div>
        )}
      </section>
    </aside>
  )
}
function App({ initial }: { initial: Workspace }) {
  const [w, setW] = useState(initial),
    [saved, setSaved] = useState(initial)
  const [index, setIndex] = useState(0),
    [tab, setTab] = useState(0),
    [modal, setModal] = useState<Modal>(null),
    [pick, setPick] = useState<Pick | null>(null)
  const [checked, setChecked] = useState<{ key: string; report: Report }>(),
    [toast, setToast] = useState(''),
    [busy, setBusy] = useState(false),
    [err, setErr] = useState('')
  const [newName, setNewName] = useState(''),
    [physics, setPhysics] = useState(inherited),
    [creditMode, setCreditMode] = useState('default'),
    [customCredits, setCustomCredits] = useState(''),
    [artifact, setArtifact] = useState<Artifact>(),
    [running, setRunning] = useState(false),
    [preview, setPreview] = useState('Pack JSON')
  const [conflict, setConflict] = useState<Pack>()
  const amount = customCredits.trim()
  const credits =
    creditMode === 'default'
      ? lib.startingCredits.default
      : creditMode === 'rich'
        ? 99000000
        : /^(?:[0-9]+|[0-9]{1,3}(?:,[0-9]{3})+)$/.test(amount)
          ? Number(amount.replace(/,/g, ''))
          : NaN
  const validCredits =
    Number.isSafeInteger(credits) && credits >= 0 && credits <= lib.startingCredits.maximum
  const upload = useRef<HTMLInputElement>(null),
    revision = useRef(initial.revision)
  const pack = w.packs.find((p) => p.id === w.active)!,
    race = pack.events[index]
  const dirty = w !== saved
  const inspectKey = JSON.stringify([w.active, w.enabled, w.packs, race?.id])
  const check = checked?.key === inspectKey ? checked.report : undefined
  const enabled = w.packs.filter((p) => w.enabled.includes(p.id)),
    count = enabled.reduce((n, p) => n + p.events.length, 0)
  const v = check?.active
  const View = views[tab]
  function open(m: Modal) {
    if (m === 'export' && modal !== 'preview') {
      setPhysics(inherited)
      setCreditMode('default')
      setCustomCredits('')
    }
    setModal(m)
    setErr('')
    setConflict(undefined)
    setNewName('')
    setPreview('Pack JSON')
    setArtifact(undefined)
  }
  function update(delta: Partial<Workspace>) {
    setW((prev) => ({ ...prev, ...delta }))
    setArtifact(undefined)
    setErr('')
  }
  function modify(p: Pack) {
    update({ packs: w.packs.map((old) => (old.id === p.id ? p : old)) })
  }
  function setEvents(events: Race[]) {
    modify({ ...pack, events })
  }
  function change(d: Partial<Race>) {
    const ai=d.ai??race.ai
    if ((d.ai || d.grid!==undefined) && ai.override && (!d.ai?.resolved || d.ai.resolved===race.ai.resolved))
      d={...d,ai:{...ai,solver:1,resolved:undefined}}
    setEvents(pack.events.map((r, i) => (i === index ? { ...r, ...d } : r)))
  }
  function select(i: number) {
    setIndex(i)
    setTab(0)
    open(null)
  }
  function choosePack(p: Pack) {
    update({ active: p.id })
    select(0)
  }
  function addPack(p: Pack) {
    update({ packs: [...w.packs, p], active: p.id, enabled: [...w.enabled, p.id] })
    select(0)
    setToast('Pack added. Save to keep your changes.')
  }
  function addRace(dup = false) {
    const next = dup
      ? { ...structuredClone(race), name: race.name.slice(0, 41) + ' copy', id: id('gtl-event-custom-') }
      : freshRace()
    if (!dup && race) {
    }
    setEvents([...pack.events, next])
    select(pack.events.length)
  }
  function delRace() {
    const refs = pack.events.filter((e) => e.requires_win === race.id)
    if (
      !confirm(
        'Remove ' +
          race.name +
          '?' +
          (refs.length
            ? ' This also clears its win link from ' + refs.map((e) => e.name).join(', ') + '.'
            : ''),
      )
    )
      return
    setEvents(
      pack.events
        .filter((e) => e !== race)
        .map((e) => (e.requires_win === race.id ? { ...e, requires_win: undefined } : e)),
    )
    select(Math.max(0, index - 1))
  }
  function removePack() {
    if (
      !confirm('Remove ' + pack.name + ' from this workspace? Previous saved drafts remain in backups.')
    )
      return
    const others = w.packs.filter((p) => p !== pack)
    update({ active: others[0].id, packs: others, enabled: w.enabled.filter((k) => k !== pack.id) })
    select(0)
  }
  async function task(fn: () => Promise<void>) {
    if (busy) return
    setBusy(true)
    setErr('')
    try {
      await fn()
    } catch (e) {
      setErr((e as Error).message)
    } finally {
      setBusy(false)
    }
  }
  function save() {
    if (!dirty || busy) return
    task(async () => {
      const res = await api<{ revision: number }>('save', { ...w, revision: revision.current })
      revision.current = res.revision
      setSaved(w)
      setToast('Workspace saved')
    })
  }
  useEffect(() => {
    let stale = false
    const timeout = setTimeout(
      () =>
        api<Report>('inspect', { legalEvent: race?.id, active: w.active, packs: w.packs, enabled: w.enabled })
          .then((report) => {
            if (!stale) setChecked({ key: inspectKey, report })
          })
          .catch((e) => {
            if (!stale) setErr(e.message)
          }),
      180,
    )
    return () => {
      stale = true
      clearTimeout(timeout)
    }
  }, [inspectKey])
  useEffect(() => {
    if (!toast) return
    const t = setTimeout(() => setToast(''), 3100)
    return () => clearTimeout(t)
  }, [toast])
  useEffect(() => {
    function key(e: KeyboardEvent) {
      if (e.ctrlKey && e.key.toLowerCase() === 's') {
        e.preventDefault()
        save()
      }
    }
    function warn(e: BeforeUnloadEvent) {
      if (dirty) {
        e.preventDefault()
        e.returnValue = true
      }
    }
    window.addEventListener('keydown', key)
    window.addEventListener('beforeunload', warn)
    return () => {
      window.removeEventListener('keydown', key)
      window.removeEventListener('beforeunload', warn)
    }
  })
  useEffect(() => {
    if (!running) return
    const t = setInterval(() => {
      api<{ state: string; code?: number; message?: string }>('status')
        .then((res) => {
          if (res.state !== 'running') {
            setRunning(false)
            if (res.code) setErr(res.message || 'Game stopped')
            else setToast('Playtest closed')
          }
        })
        .catch((e) => {
          setErr(e.message)
          setRunning(false)
        })
    }, 1800)
    return () => clearInterval(t)
  }, [running])
  function importFile(f: File) {
    task(async () => {
      if (f.size > 2000000) throw Error('Choose a JSON pack under 2 MB.')
      const text=await f.text()
      let p:Pack
      try{p=await api<Pack>('import',{text})}
      catch(e){
        if(!(e instanceof Error) || !e.message.includes('Verification needed'))throw e
        if(!confirm('This pack uses new measured builds. Verify them in an isolated GT99 process before importing?'))return
        const checked=await api<{pack:Pack;added:Kit[]}>('import',{text,verify:true})
        p=checked.pack
        for(const k of checked.added)if(!kitMap.has(k.id)){kitMap.set(k.id,k);lib.kits.push(k)}
      }
      const all = new Set(w.packs.flatMap((x) => x.events.map((e) => e.id)))
      if (w.packs.some((x) => x.id === p.id) || p.events.some((e) => all.has(e.id))) setConflict(p)
      else addPack(p)
    })
  }
  function picked(ids: string[]) {
    if (!pick) return
    const i = pick.slot ?? 0
    switch (pick.kind) {
      case 'track':
        change({ rounds: race.rounds.map((x, n) => (n === i ? { ...x, track: ids[0] } : x)) })
        break
      case 'prize':
        change({ prize: ids[0] })
        break
      case 'allow':
        change({ player: { ...race.player, cars: ids.length ? ids : undefined } })
        break
      case 'ai':
        change({ ai: { ...race.ai, cars: ids.length ? ids : undefined } })
        break
      case 'kit':
        change({ ai: { ...race.ai, slots: race.ai.slots!.map((x, n) => (n === i ? ids[0] : x)) } })
        break
    }
    setPick(null)
  }
  function review(cid: string, tag?: Review) {
    const reviews = { ...w.reviews }
    if (tag) reviews[cid] = tag
    else delete reviews[cid]
    update({ reviews })
  }
  const failure = err && <Note err>{err}</Note>
  const importButton = (
    <>
      <input
        hidden
        type="file"
        ref={upload}
        accept=".json,application/json"
        onChange={(e) => {
          const f = e.target.files?.[0]
          e.target.value = ''
          if (f) importFile(f)
        }}
      />
      <button onClick={() => upload.current?.click()} disabled={busy}>
        <Upload />
        Import pack
      </button>
      <button onClick={() => window.open('/adapt.html','_blank','noopener')}>Review missing IDs</button>
    </>
  )
  function downloadPack() {
    download(pack.id, pack)
  }
  const enList = (
    <div className="packList">
      {w.packs.map((p) => (
        <div key={p.id} className={'packRow ' + (p === pack ? 'active' : '')}>
          <input
            type="checkbox"
            title="Include in playtest"
            aria-label={'Enable ' + p.name}
            checked={w.enabled.includes(p.id)}
            onChange={() => update({ enabled: toggle(w.enabled, p.id) })}
          />
          <button className="textbtn grow" onClick={() => choosePack(p)}>
            {p.name || 'Untitled pack'}
            <small>
              {p.events.length} events{p.author ? ' · ' + p.author : ''}
            </small>
          </button>
          {modal === 'packs' && (
            <button
              className="icon"
              title={'Edit ' + p.name}
              onClick={() => {
                update({ active: p.id })
                setIndex(0)
                setTab(0)
              }}
            >
              <Settings2 />
            </button>
          )}
        </div>
      ))}
    </div>
  )
  return (
    <div className="workspace">
      <aside className="sidebar">
        <div className="brand">
          <div className="logomark">
            <Flag />
          </div>
          <div>
            GT99<span>LAB</span>
            <small>Event Studio</small>
          </div>
        </div>
        <button className="sideLink" onClick={() => open('packs')}>
          <Layers3 />
          Event packs
          <span className="grow" />
          <span className="counter">{w.packs.length}</span>
          <ChevronRight />
        </button>
        <div className="divider" />
        <div className="sideLabel">
          Editing pack
          <button className="icon" title="Pack settings" onClick={() => open('packs')}>
            <Settings2 />
          </button>
        </div>
        <div className="select dark">
          <select
            aria-label="Active pack"
            value={pack.id}
            onChange={(e) => choosePack(w.packs.find((x) => x.id === e.target.value)!)}
          >
            {w.packs.map((p) => (
              <option key={p.id} value={p.id}>
                {p.name || 'Untitled'}
              </option>
            ))}
          </select>
          <ChevronDown />
        </div>
        <div className="sideLabel eventsLabel">
          Events · {pack.events.length}
          <button
            className="icon"
            title="New event"
            disabled={pack.events.length >= 12}
            onClick={() => addRace()}
          >
            <Plus />
          </button>
        </div>
        <nav className="eventList">
          {pack.events.map((r, i) => {
            return (
              <div key={r.id}>
                <button
                  aria-current={i === index ? 'page' : undefined}
                  className={'sideLink ' + (i === index ? 'chosen' : '')}
                  onClick={() => select(i)}
                >
                  <span className="index">{(i + 1).toString().padStart(2, '0')}</span>
                  <span className="ellipsis">{r.name || 'Untitled'}</span>
                  <span className="grow" />
                  {r.requires_win && <LockKeyhole />}
                </button>
              </div>
            )
          })}
          <button
            className="sideLink addEvent"
            disabled={pack.events.length >= 12}
            onClick={() => addRace()}
          >
            <Plus />
            Add event
          </button>
        </nav>
        <div className="sideLabel">Library</div>
        <button className="sideLink" onClick={() => setPick({ kind: 'car' })}>
          <CarFront />
          Cars
          <span className="grow" />
          <span className="counter">{lib.cars.length.toLocaleString()}</span>
        </button>
        <button className="sideLink" onClick={() => setPick({ kind: 'track' })}>
          <Route />
          Tracks
          <span className="grow" />
          <span className="counter">{lib.tracks.length}</span>
        </button>
        <div className="divider" />
        <div className="sideFoot">
          <span className="dot" />
          Local workspace
          <span className="grow" />
          v1.0
        </div>
      </aside>
      <main>
        <header className="top">
          <button className="crumb" onClick={() => open('packs')}>
            <Layers3 />
            <span className="ellipsis">{pack.name || 'Untitled'}</span>
          </button>
          <ChevronRight />
          <span className="muted">Events</span>
          <div className="grow" />
          <span className={'saveState ' + (dirty ? 'dirty' : '')}>
            {dirty ? 'Unsaved changes' : 'Saved'}
          </span>
          <button onClick={save} disabled={!dirty || busy} title="Save workspace (Ctrl+S)">
            <Save />
            Save
          </button>
          <button className="primary" onClick={() => open('export')}>
            <ArrowUpRight />
            Export &amp; test
          </button>
        </header>
        <div className="canvas" key={pack.id + ':' + (race?.id || 'empty')}>
          {!modal && failure}
          {!race ? (
            <section className="emptyPack">
              <FilePlus2 />
              <h1>{pack.name}</h1>
              <p>Add a race to get started. Player rules and custom rivals are optional.</p>
              <button className="primary" onClick={() => addRace()}>
                <Plus />
                Add first event
              </button>
            </section>
          ) : (
            <>
              <div className="titlebar">
                <div className="grow">
                  <div className="row wrap">
                    <h1>{race.name || 'Untitled event'}</h1>
                    <CheckState v={v} />
                  </div>
                  <div className="row idline">
                    <code>{race.id}</code>
                    <button
                      className="icon"
                      title="Copy event ID"
                      onClick={() =>
                        navigator.clipboard
                          .writeText(race.id)
                          .then(() => setToast('Event ID copied'))
                          .catch(() => setErr('Select the ID to copy it manually.'))
                      }
                    >
                      <Copy />
                    </button>
                  </div>
                </div>
                <Move
                  index={index}
                  total={pack.events.length}
                  label="event"
                  on={(d) => {
                    setEvents(arraySwap(pack.events, index, index + d))
                    setIndex(index + d)
                  }}
                />
                <button onClick={() => addRace(true)} disabled={pack.events.length >= 12}>
                  <Copy />
                  Duplicate
                </button>
                <button className="icon danger" title="Delete event" onClick={delRace}>
                  <Trash2 />
                </button>
              </div>
              <div className="tabs">
                {[<Flag />, <ShieldCheck />, <Users />, <Trophy />].map((icon, i) => (
                  <button key={i} aria-pressed={tab === i} onClick={() => setTab(i)}>
                    {icon}
                    {tabs[i]}
                  </button>
                ))}
              </div>
              {v?.error && <Note err>{v.error}</Note>}
              <div className="editorLayout">
                <div className="forms">
                  <View
                    key={race.id+'-'+tab}
                    pack={pack}
                    reviews={w.reviews}
                    race={race}
                    change={change}
                    pick={setPick}
                    grid={v?.grids?.[race.id]}
                    error={v?.aiErrors?.[race.id]}
                    legal={check?.legal[race.id] || []}
                  />
                </div>
                <Preview r={race} pack={pack} grid={v?.grids?.[race.id]} go={setTab} />
              </div>
            </>
          )}
        </div>
      </main>
      {modal === 'packs' && (
        <Dialog
          wide
          title="Event packs"
          subtitle="Open a pack by name. Select up to 6 packs and 12 events. Each checked pack gets its own in-game tile."
          close={() => open(null)}
          footer={
            <>
              {importButton}
              <button onClick={() => open('new')}>
                <Plus />
                New pack
              </button>
              <span className="grow" />
              <button className="primary" onClick={() => open(null)}>
                Done
              </button>
            </>
          }
        >
          {failure}
          {conflict && (
            <Note err>
              This pack or one of its IDs already exists. Importing a copy gives it fresh IDs and updates
              its internal links.
              <div className="row spaced">
                <button onClick={() => addPack(clonePack(conflict))}>Import as copy</button>
                <button onClick={() => setConflict(undefined)}>Cancel</button>
              </div>
            </Note>
          )}
          <div className="packGrid">
            <div>
              <div className="row">
                <h3>Library</h3>
                <span className="grow" />
                <small>{count} / 12 enabled events</small>
              </div>
              {enList}
              {check?.joined.error && <Note err>{check.joined.error}</Note>}
            </div>
            <div className="forms">
              <h3>Pack details</h3>
              <Text
                label="Pack name"
                v={pack.name}
                max={24}
                hint="In-game tile · 1–24 printable ASCII characters"
                on={(name) => modify({ ...pack, name })}
              />
              <Text
                label="Author"
                v={pack.author}
                max={90}
                on={(author) => modify({ ...pack, author })}
              />
              <Field label="Description">
                <textarea
                  rows={3}
                  value={pack.description}
                  maxLength={1200}
                  onChange={(e) => modify({ ...pack, description: e.target.value })}
                />
              </Field>
              <code>{pack.id}</code>
              <div className="row wrap">
                <button onClick={() => addPack(clonePack(pack))}>
                  <Copy />
                  Duplicate pack
                </button>
                <button className="danger" disabled={w.packs.length === 1} onClick={removePack}>
                  <Trash2 />
                  Remove
                </button>
              </div>
              <small>
                Save keeps all drafts, enabled packs and local classifications. Each previous save stays
                in the backups folder.
              </small>
            </div>
          </div>
        </Dialog>
      )}
      {modal === 'new' && (
        <Dialog
          title="New event pack"
          close={() => open('packs')}
          footer={
            <>
              <button onClick={() => open('packs')}>Cancel</button>
              <button
                className="primary"
                disabled={!newName.trim()}
                onClick={() => addPack(freshPack(newName.trim()))}
              >
                Create pack
              </button>
            </>
          }
        >
          <Text
            label="Pack name"
            v={newName}
            max={24}
            hint="In-game tile · 1–24 printable ASCII characters"
            on={setNewName}
            placeholder="e.g. Historic Sprint Series"
          />
          <p className="hint">New packs start empty and enabled. Every event gets its own stable ID.</p>
        </Dialog>
      )}
      {modal === 'export' && (
        <Dialog
          wide
          title="Export & test"
          subtitle="Share one portable pack, or combine enabled packs for a clean local test."
          close={() => open(null)}
          footer={
            <>
              <button onClick={() => open('preview')}>
                <FileJson />
                Preview data
              </button>
              <span className="grow" />
              <button onClick={() => open(null)}>Done</button>
            </>
          }
        >
          {failure}
          <div className="packGrid">
            <div className="forms">
              <div className="row">
                <h3>Share this pack</h3>
                <CheckState v={v} />
              </div>
              <strong>{pack.name || 'Untitled'}</strong>
              <small>{pack.events.length} events · GT99 pack v1</small>
              {v?.error && <Note err>{v.error}</Note>}
              <button className="primary" disabled={busy || !v?.ok} onClick={() => task(async () => {
                const result = await api<{ text: string }>('player-export', {pack})
                const a = document.createElement('a')
                const url = URL.createObjectURL(new Blob([result.text], {type:'application/json'}))
                a.href = url
                a.download = pack.id + '.json'
                a.click()
                setTimeout(() => URL.revokeObjectURL(url), 2000)
              })}>
                <Download /> Export pack JSON
              </button>
              <p>One editable JSON with compiled grids. Drop it into EVENTS next to game.exe and launch GT99 with Player installed. Matching title indexes are required.</p>
              <small>Import this file back into Studio to make changes. Re-export after editing.</small>
              <small>
                Exports and playtests use the current edits. Save separately to keep the draft.
              </small>
              {!v?.ok && <button onClick={downloadPack}>Download draft for recovery</button>}
            </div>
            <div className="forms">
              <div className="row">
                <h3>Playtest selection</h3>
                <CheckState v={check?.joined} />
              </div>
              {enList}
              <small>
                {enabled.length} / 6 packs · {count} / 12 in-game events
              </small>
              <div className={creditMode === 'custom' ? 'pair' : undefined}>
                <Select
                  label="Starting credits"
                  v={creditMode}
                  on={(v) => {
                    setCreditMode(v)
                    setArtifact(undefined)
                  }}
                  opts={[
                    ['default', money(lib.startingCredits.default) + ' (default)'],
                    ['rich', money(99000000)],
                    ['custom', 'Custom amount'],
                  ]}
                />
                {creditMode === 'custom' && (
                  <Field label="Custom credits">
                    <input
                      aria-label="Custom credits"
                      inputMode="numeric"
                      placeholder="0–99,999,999"
                      aria-invalid={!validCredits}
                      value={customCredits}
                      onChange={(e) => {
                        setCustomCredits(e.target.value)
                        setArtifact(undefined)
                      }}
                    />
                  </Field>
                )}
              </div>
              {!validCredits && (
                <Note err>Enter a whole number from 0 to {money(lib.startingCredits.maximum)}</Note>
              )}
              <PhysicsSettings
                disabled={busy || running}
                value={physics}
                onChange={(v) => {
                  setPhysics(v)
                  setArtifact(undefined)
                }}
              />
              {check?.joined.error && <Note err>{check.joined.error}</Note>}
              <button
                disabled={!check?.joined.ok || busy || running || !validCredits}
                onClick={() =>
                  task(async () =>
                    setArtifact(
                      await api<Artifact>('prepare', {
                        packs: enabled,
                        settings: physics,
                        startingCredits: credits,
                      }),
                    ),
                  )
                }
              >
                <FolderOpen />
                {artifact ? 'Prepare another fresh test' : 'Prepare fresh test'}
              </button>
              {artifact ? (
                <>
                  <Note>
                    <strong>Isolated test ready</strong> · {money(artifact.startingCredits)}
                    <br />
                    <code>{artifact.path}</code>
                    <p>
                      Prepared with {artifact.settings.physics} ·{' '}
                      {artifact.settings['league-physics'] === 'league' ? 'By league' : 'My setting'}.
                      Play.cmd reopens this save and config.
                    </p>
                  </Note>
                  <button
                    className="primary"
                    disabled={busy || running}
                    onClick={() =>
                      task(async () => {
                        await api('launch', { token: artifact.token })
                        setRunning(true)
                      })
                    }
                  >
                    <Gamepad2 />
                    {running ? 'Game running' : 'Launch GT99'}
                  </button>
                </>
              ) : (
                <small>
                  New tests start with a Skyline and Mini. Starting credits apply once. Play.cmd keeps
                  your saved balance.
                </small>
              )}
            </div>
          </div>
        </Dialog>
      )}
      {modal === 'preview' && (
        <Dialog
          wide
          title="Export preview"
          close={() => {
            setModal('export')
          }}
          footer={
            <>
              <button onClick={() => setModal('export')}>Back to export</button>
            </>
          }
        >
          <div className="row wrap">
            {['Pack JSON', 'Enabled events', 'Custom TSV', 'Resolved grids'].map((x) => (
              <button key={x} aria-pressed={preview === x} onClick={() => setPreview(x)}>
                {x}
              </button>
            ))}
          </div>
          <pre>
            {preview === 'Pack JSON'
              ? JSON.stringify(pack, null, 2)
              : !check?.joined.ok
                ? check?.joined.error || 'Validating…'
                : preview === 'Custom TSV'
                  ? check.joined.tsv
                  : JSON.stringify(
                      preview === 'Resolved grids' ? check.joined.grids : check.joined.native,
                      null,
                      2,
                    )}
          </pre>
        </Dialog>
      )}
      {pick && (
        <Picker
          pick={pick}
          race={race}
          reviews={w.reviews}
          review={review}
          close={() => setPick(null)}
          apply={picked}
          legal={check?.legal[race?.id] || []}
        />
      )}
      {toast && (
        <div className="toast" role="status">
          <Check />
          {toast}
        </div>
      )}
    </div>
  )
}
const root = createRoot(document.getElementById('root')!)
root.render(<div className="emptyPack">Loading the local catalogue…</div>)
Promise.all([api<Workspace>('state'), api<Parameters<typeof init>[0]>('library')])
  .then(([w, l]) => {
    if (
      !l.packMenus ||
      !l.rmEntry ||
      !l.fittedRivals ||
      !l.gt1Rivals ||
      !l.stockPace ||
      !l.defaults ||
      !l.compounds ||
      !l.catalogue || !l.expanded || !l.startingCredits
    )
      throw Error(
        'An earlier editor service is still running. Save open tabs, stop the old GT99LAB Event Studio console with Ctrl+C, then reopen GT99LAB Event Studio.cmd.',
      )
    init(l)
    root.render(<App initial={w} />)
  })
  .catch((e) =>
    root.render(
      <div className="emptyPack">
        <h2>Couldn’t open workspace</h2>
        <p>{e.message}</p>
        <button onClick={() => location.reload()}>Retry</button>
      </div>,
    ),
  )
