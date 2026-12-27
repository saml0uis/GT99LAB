export type Car = {
  car_id: string
  source: string
  name: string
  maker: string | null
  model: string | null
  variant: string | null
  maker_country: string | null
  year: number | null
  drive: string | null
  rated_ps: number | null
  mass_kg: number | null
  length_mm: number | null
  width_mm: number | null
  height_mm: number | null
  displacement_cc: number | null
  aspiration: string | null
  inference?: {style: string | null; confidence: string; evidence: string; reference?: string}
  correction?: Review
  rival_class?: 'factory' | 'road' | 'rally' | null
  rm_body?: string
  rm_fee?: number
  stock_ps: number | null
  stock_kg: number | null
  rating_status: string
  theme_racecar: boolean | null
  theme_rally: boolean | null
  body_hints: string[] | null
  derived_tags: string[] | null
  hand_tags: string[] | null
  price_credits: number | null
  sha256: string
}
export type Kit = {
  measured?: boolean
  rm_fitted?: boolean
  body?: string
  aero?: [number, number]
  id: string
  car: string
  ps: number
  kg: number
  front?: string
  rear?: string
  parts: string[]
  base?: number[]
  source: string
}
export type Track = { id: string; name: string; meters: number | null }
export type PaceRow = {
  id: string
  name: string
  league: string
  level: string
  pace: number[]
  highlight?: string
}
export type TestSettings = { physics: string; 'league-physics': string }
export type Library = {
  catalogue:{models:number;converted:number;fixed:number;fits:number}
  startingCredits: { default: number; maximum: number }
  compounds: Record<string, string>
  stockPace: PaceRow[]
  defaults: TestSettings
  cars: Car[]
  tracks: Track[]
  kits: Kit[]
  expanded: { parts: string[][]; models: [string,string|null,[number,number,number,number,string][]][] }
  tags: string[]
  countries: string[]
  bodies: string[]
  gridSizes: number[]
  packMenus: boolean
  rmEntry: boolean
  fittedRivals: boolean
  gt1Rivals: boolean
}
export type BodyFilter = { body_v1?: string; body_add?: string[]; body_remove?: string[] }
export type AI = BodyFilter & {
  solver?: 1
  seed?: number
  resolved?:{version:1;inputs:string;recipes:string;slots:Kit[]}
  override: boolean
  rm_source?: 'gt1' | 'gt2' | 'mixed'
  rival_class?: 'race' | 'factory' | 'road'
  rm_base_only?: boolean
  rm_fitted?: boolean
  allow_duplicates?: boolean
  ps?: number[]
  kg?: number[]
  target?: { ps: number; kg: number }
  slots?: (string | null)[]
  cars?: string[]
  tires_exact?: string
  tires_max?: string
}
export type Rules = BodyFilter & Record<string, string | number | string[] | undefined>
export type Round = { track: string; laps: number }
export type Race = {
  id: string
  name: string
  category: string
  page: string
  roundNames: string[]
  player: Rules
  ai: AI
  rounds: Round[]
  pays: number[]
  prize: string | null
  grid?: number
  requires_win?: string
  bonus?: number
  level?: string
  pace?: number[]
  part_tier?: number
}
export type Pack = {
  id: string
  name: string
  author: string
  format: string
  description: string
  events: Race[]
}
export type Review = { body: string; note: string; sha256: string }
export type Workspace = {
  revision: number
  active: string
  enabled: string[]
  reviews: Record<string, Review>
  packs: Pack[]
}
export type Validation = {
  ok: boolean
  error?: string
  tsv?: string
  native?: object
  grids?: Record<string, Kit[]>
  aiErrors?: Record<string, string>
}
export type Report = { active: Validation; joined: Validation; legal: Record<string, string[]> }
export type Artifact = { path: string; token: string; settings: TestSettings; startingCredits: number }
export type Pick = { kind: 'car' | 'track' | 'prize' | 'allow' | 'ai' | 'kit'; slot?: number }
export async function api<T>(name: string, data: unknown = {}): Promise<T> {
  const res = await fetch('/api/' + name, {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json',
      'X-Editor': document.querySelector('meta[name="editor-token"]')!.getAttribute('content')!,
    },
    body: JSON.stringify(data),
  })
  const value = await res.json()
  if (!res.ok) throw Error(value.error || 'Editor connection failed')
  return value
}
export const money = (n: number) => Number(n).toLocaleString('en-US') + ' Cr.'
export const km = (n: number | null) => (n ? (n / 1000).toFixed(2) + ' km' : 'Distance unknown')
export const id = (prefix: string) => prefix + crypto.randomUUID().replaceAll('-', '').slice(0, 20)
export function freshRace(): Race {
  return {
    id: id('gtl-event-custom-'),
    name: 'New race',
    category: 'Club racing',
    page: 'Sprints',
    roundNames: ['Opening race'],
    rounds: [{ track: defaultTrack, laps: 1 }],
    pays: [10000, 5000, 3000, 2000, 1500, 1000],
    prize: installed('prize'),
    player: {},
    ai: { override: false },
  }
}
export function freshPack(name: string): Pack {
  return { id: id('pack-'), format: 'gt99-pack/1', name, author: '', description: '', events: [] }
}
export function autoAI(grid: number): AI {
  return {
    solver:1,
    override: true,
    ps: [250, 300],
    kg: [1000, 1400],
    target: { ps: 295, kg: 1050 },
    slots: Array(grid - 1).fill(null),
  }
}
export function download(name: string, data: unknown) {
  const a = document.createElement('a')
  const url = URL.createObjectURL(
    new Blob([JSON.stringify(data, null, 2) + '\n'], { type: 'application/json' }),
  )
  a.href = url
  a.download = name + '.json'
  a.click()
  setTimeout(() => URL.revokeObjectURL(url), 2000)
}
export function arraySwap<T>(arr: T[], a: number, b: number) {
  const copy = [...arr]
  ;[copy[a], copy[b]] = [copy[b], copy[a]]
  return copy
}
export function toggle<T>(arr: T[], val: T) {
  return arr.includes(val) ? arr.filter((x) => x !== val) : [...arr, val]
}
export let lib: Library
export const carMap = new Map<string, Car>(),
  trackMap = new Map<string, Track>(),
  kitMap = new Map<string, Kit>()
export function rivalLabel(k: Kit) {
  if (k.rm_fitted) return 'RM fitted'
  const kind = carMap.get(k.car)?.rival_class
  return kind === 'factory' ? 'Factory racer' : kind === 'road' ? 'Road' : kind === 'rally' ? 'Rally' : 'Base body'
}
export function catalogueStyle(c: Car, reviews: Record<string,Review>) {
  return (reviews[c.car_id]?.sha256===c.sha256 && reviews[c.car_id].body) ||
    c.correction?.body || c.inference?.style || 'Unknown'
}
export function matchesStyle(style:string, actual?:string|null) {
  return style==='Open top' ? actual==='Roadster' || actual==='Convertible' : style===actual
}
export function inBody(c: Car, rule?: BodyFilter) {
  if (!rule?.body_v1) return true
  return !!c.inference && (matchesStyle(rule.body_v1,c.inference.style) || !!rule.body_add?.includes(c.car_id))
    && !rule.body_remove?.includes(c.car_id)
}
export function bodySnapshot(style:string, reviews:Record<string,Review>):BodyFilter {
  const add:string[]=[],remove:string[]=[]
  if (style) for(const c of lib.cars) {
    if(!c.inference || (!reviews[c.car_id] && !c.correction))continue
    const was=matchesStyle(style,c.inference.style), now=matchesStyle(style,catalogueStyle(c,reviews))
    if(was!==now)(now?add:remove).push(c.car_id)
  }
  return {body_v1:style || undefined,body_add:add.length?add:undefined,body_remove:remove.length?remove:undefined}
}
export const converted = new Set<string>()
export const measured = new Set<string>()
export function init(l: Library) {
  lib = l
  for (const c of l.cars) carMap.set(c.car_id, c)
  for (const t of l.tracks) trackMap.set(t.id, t)
  for(const [car,body,rows] of l.expanded.models){
    for(const [rm,ps,kg,parts,id] of rows){
      l.kits.push({car,id,ps,kg,parts:l.expanded.parts[parts],measured:true,source:'Measured',
        ...(rm && body?{body,rm_fitted:true}:{})})
    }
  }
  l.expanded.models=[]
  for (const k of l.kits) {
    kitMap.set(k.id, k)
    if (k.rm_fitted) converted.add(k.car)
    else measured.add(k.car)
  }
}
export const licenceNames = ['B', 'A', 'IC', 'IB', 'IA', 'S']
export function grade(tier: number) {
  return tier < 3 ? 'Tuned' : tier === 3 ? 'Tuned or Works' : 'Works'
}
export function rewardText(r: Race) {
  if (r.prize !== null) return carName(r.prize)
  return r.part_tier === undefined ? 'Credits only' : grade(r.part_tier) + ' part'
}
export function carName(id: string) {
  return carMap.get(id)?.name || id
}
export function source(s: string) {
  return s.toUpperCase().replace('A-SPEC', 'A-Spec')
}
const installed = (name: string) => document.querySelector<HTMLMetaElement>('meta[name="'+name+'"]')!.content
export const sources = installed('sources').split(',')
export const defaultTrack = installed('track')
export const rmDefault = sources.includes('gt2') ? 'gt2' : 'gt1'
export const rmChoices: [string,string][] = []
if(sources.includes('gt2')) rmChoices.push(['gt2','GT2 only'])
if(sources.includes('gt1')) rmChoices.push(['gt1','GT1 only'])
if(rmChoices.length===2) rmChoices.push(['mixed','GT1 + GT2'])
