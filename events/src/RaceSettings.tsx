import { useState } from 'react'
import { ChevronDown, Gauge } from 'lucide-react'
import { lib, licenceNames, type Race, type PaceRow, type TestSettings } from './model'
import { Field, Num, Select } from './shared'

const caps = (s: string) => s.charAt(0).toUpperCase() + s.slice(1)
const levelText = (level: string, pace: number[]) => level.toUpperCase() + ' · ' + pace.join('–') + ' s'
const option = (row: PaceRow, name: string) => (
  <option key={row.id} value={row.id}>
    {name} · {levelText(row.level, row.pace)}
  </option>
)

export function PaceSettings({ race, change }: { race: Race; change: (patch: Partial<Race>) => void }) {
  const [id, setId] = useState('')
  const level = race.level ?? 'b'
  const pace = race.pace ?? [113, 124]
  const rows = lib.stockPace
  const choice = rows.find((x) => x.id === id)
  const matches = rows.filter((x) => x.level === level && x.pace[0] === pace[0] && x.pace[1] === pace[1])
  const exact = !!choice && matches.includes(choice)
  const current = exact ? choice : matches[0]
  const missing = race.pace === undefined && race.level === undefined
  const leagues = [...new Set(rows.map((x) => x.league))]
  const quick = rows
    .filter((x) => x.highlight)
    .sort((a, b) => (a.pace[0] === b.pace[0] ? 0 : b.pace[0] - a.pace[0]))
  return (
    <section className="box paceBox">
      <div className="boxhead">
        <h3>
          <Gauge />
          AI strength &amp; pace
        </h3>
        <span className="source">{levelText(level, pace)}</span>
      </div>
      <p className="hint" aria-live="polite">
        <strong>{missing ? 'Default' : current ? 'Stock match' : 'Custom'}</strong>
        {current &&
          ' · ' +
            caps(current.league) +
            ' / ' +
            current.name +
            (matches.length > 1 ? ' and ' + (matches.length - 1) + ' others' : '')}
        {!current && race.pace === undefined && ' · Default Sunday Cup pace'}
      </p>
      <div className="paceChooser">
        <Field label="Stock AI preset">
          <div className="select">
            <select aria-label="Stock AI preset" value={id} onChange={(e) => setId(e.target.value)}>
              <option value="">Choose a preset or stock event…</option>
              <optgroup label="Quick picks">
                {quick.map((x) =>
                  option(
                    x,
                    x.highlight && x.name.startsWith(x.highlight)
                      ? x.name
                      : x.highlight + ' · ' + x.name,
                  ),
                )}
              </optgroup>
              {leagues.map((l) => (
                <optgroup key={l} label={caps(l) + ' league'}>
                  {rows.filter((x) => x.league === l && !x.highlight).map((x) => option(x, x.name))}
                </optgroup>
              ))}
            </select>
            <ChevronDown />
          </div>
        </Field>
        <button
          disabled={!choice || exact}
          onClick={() => {
            if (choice) change({ level: choice.level, pace: [...choice.pace] })
          }}
        >
          Apply preset
        </button>
      </div>
      {choice && !exact && (
        <p className="paceSource">
          {caps(choice.league)} / {choice.name} · {levelText(choice.level, choice.pace)} · Copies level
          and pace only
        </p>
      )}
      <p className="hint">
        AI strength runs from B to S. Pace is measured in seconds on Special Stage Route 5 and Laguna
        Seca. It sets no lap-time target on your track.
      </p>
      <p className="hint">
        {race.ai.override
          ? 'With a custom grid, level selects the driver profile. Changing pace leaves your kits and PS/kg limits intact.'
          : 'Vanilla AI uses lower seconds to select a faster field. Game difficulty also affects tuning.'}
      </p>
      <details className="spaced">
        <summary>Manual AI settings</summary>
        <div className="triples spaced">
          <Select
            label="AI licence level"
            v={level}
            opts={licenceNames.map((x) => [x.toLowerCase(), x])}
            on={(level) => change({ level })}
          />
          {[0, 1].map((i) => (
            <Num
              key={i}
              label={i ? 'Slow end (s)' : 'Fast end (s)'}
              max={999}
              step={0.01}
              v={pace[i]}
              on={(v) => {
                const next = [...pace]
                next[i] = v
                change({ pace: next })
              }}
            />
          ))}
        </div>
        <p className="hint">
          Fast ≤ slow. Values are reference seconds, from 1 to 999. The AI level is separate from entry
          licences and part rewards.
        </p>
      </details>
    </section>
  )
}

export function PhysicsSettings({
  value,
  onChange,
  disabled,
}: {
  value: TestSettings
  onChange: (v: TestSettings) => void
  disabled: boolean
}) {
  const effective = (key: keyof TestSettings) =>
    value[key] === 'inherit' ? lib.defaults[key] : value[key]
  const byLeague = effective('league-physics') === 'league'
  const profile = effective('physics')
  const hints: Record<string, string> = {
    classic: 'Classic uses GT2 handling at 30 steps/s.',
    amateur: 'Amateur adds grip with GT3-style handling at 60 steps/s.',
    professional: 'Professional runs at 120 steps/s with cold tyres.',
    master: 'Master runs at 360 steps/s. Tyres can overheat.',
    modern: 'Modern uses the custom parameters in game.cfg.',
  }
  return (
    <fieldset className="testPhysics" disabled={disabled}>
      <legend>Playtest physics</legend>
      <div className="pair">
        <Select
          label="Physics"
          v={value.physics}
          on={(physics) => onChange({ ...value, physics })}
          opts={[
            ['inherit', 'Inherit · ' + caps(lib.defaults.physics)],
            ['classic', 'Classic'],
            ['amateur', 'Amateur'],
            ['professional', 'Professional'],
            ['master', 'Master'],
            ['modern', 'Modern · config'],
          ]}
        />
        <Select
          label="League physics"
          v={value['league-physics']}
          on={(v) => onChange({ ...value, 'league-physics': v })}
          opts={[
            [
              'inherit',
              'Inherit · ' + (lib.defaults['league-physics'] === 'league' ? 'By league' : 'My setting'),
            ],
            ['own', 'My setting'],
            ['league', 'By league'],
          ]}
        />
      </div>
      <p className="hint">
        {byLeague
          ? 'By league uses Classic for Custom Events in Open League, even with Master selected.'
          : hints[profile] || 'Check the shared game.cfg before preparing.'}{' '}
        Applies to this whole test. Pack files stay unchanged.
      </p>
    </fieldset>
  )
}
