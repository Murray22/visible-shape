// Data shapes and loading for the shape explorer.  The browser only displays what scripts/visible_shape_media.py --explorer wrote.
// Coordinates: a = metres from the own goal line (larger = higher up the pitch), b = lateral metres; stored to 0.1 m.
// Line heights are stored at full precision.

export type Pt = [number, number]
export type Third = 0 | 1                                       // 0 = own third, 1 = middle third (of the ball)

export interface MaskRec {
  d: [number, number]                                           // donor camera view: match id, frame
  poly: number                                                  // index into MatchDoc.polys (a,b,a,b,...)
  v: number                                                     // visible flags, bit s set = defender slot s visible
  h: Pt[]                                                       // fill-in spots of the hidden defenders, in slot order
  V: number                                                     // visible-only line height
  F: number                                                     // fill-in line height
  E: number                                                     // estimate line height
}

export interface FrameRec {
  f: number                                                     // tracking frame number
  t: Third
  tm: number                                                    // index into MatchDoc.teams (the defending team)
  ball: Pt
  lh: number                                                    // true line height
  p: [number, number, number, number][]                         // 10 defenders: a, b, role index, group index
  m: MaskRec[]                                                  // the camera views
}

export interface MatchDoc {
  match: number
  L: number
  W: number
  teams: { id: number; name: string | null }[]
  roles: string[]
  groups: string[]
  polys: number[][]
  frames: FrameRec[]
}

export interface IndexMatch { match: number; file: string; n_frames: number; L: number; W: number; teams: string[]; bytes: number }

export interface IndexDoc {
  version: number
  n_masks: number
  n_matches: number
  n_frames: number
  n_pairs: number
  total_bytes: number
  thinning: { keep_every: number; rule: string }
  pooled_rmse_m: { V: number; F: number; E: number }
  matches: IndexMatch[]
}

export interface Player {
  a: number; b: number; role: string; group: string
  visible: boolean
  fill: Pt | null                                               // fill-in spot, hidden defenders only
}

export interface PairView {
  ball: Pt
  players: Player[]
  polygon: Pt[]
  heights: { truth: number; V: number; F: number; E: number }
  errors: { V: number; F: number; E: number }                   // method minus truth
  hidden: number
  donor: { match: number; frame: number }
}

export function popcount(v: number): number {
  let n = 0
  for (let x = v; x > 0; x >>= 1) n += x & 1
  return n
}

/** Everything the pitch and the readout show for one frame and one camera view. */
export function pairView(doc: MatchDoc, frame: FrameRec, mask: number): PairView {
  const mk = frame.m[mask]
  if (!mk) throw new Error(`camera view ${mask + 1} is not in frame ${frame.f}`)
  const hid = [...mk.h]
  const players: Player[] = frame.p.map((p, s) => {
    const visible = ((mk.v >> s) & 1) === 1
    return { a: p[0], b: p[1], role: doc.roles[p[2]], group: doc.groups[p[3]], visible, fill: visible ? null : (hid.shift() ?? null) }
  })
  const poly = doc.polys[mk.poly]
  const polygon: Pt[] = []
  for (let k = 0; k + 1 < poly.length; k += 2) polygon.push([poly[k], poly[k + 1]])
  return {
    ball: frame.ball, players, polygon,
    heights: { truth: frame.lh, V: mk.V, F: mk.F, E: mk.E },
    errors: { V: mk.V - frame.lh, F: mk.F - frame.lh, E: mk.E - frame.lh },
    hidden: mk.h.length,
    donor: { match: mk.d[0], frame: mk.d[1] },
  }
}

export type Fetcher = (url: string) => Promise<{ ok: boolean; status: number; json(): Promise<unknown> }>

const defaultFetch: Fetcher = (url) => fetch(url)

async function getJson<T>(url: string, f: Fetcher): Promise<T> {
  const r = await f(url)
  if (!r.ok) throw new Error(`could not load ${url} (${r.status})`)
  return (await r.json()) as T
}

export function loadIndex(base = './', f: Fetcher = defaultFetch): Promise<IndexDoc> {
  return getJson<IndexDoc>(`${base}data/index.json`, f)
}

/** Loads one match file the first time it is asked for and remembers it. */
export function makeMatchLoader(index: IndexDoc, base = './', f: Fetcher = defaultFetch) {
  const cache = new Map<number, Promise<MatchDoc>>()
  return (match: number): Promise<MatchDoc> => {
    const entry = index.matches.find((m) => m.match === match)
    if (!entry) return Promise.reject(new Error(`match ${match} is not in the data`))
    let p = cache.get(match)
    if (!p) {
      p = getJson<MatchDoc>(`${base}data/${entry.file}`, f)
      p.catch(() => cache.delete(match))
      cache.set(match, p)
    }
    return p
  }
}
