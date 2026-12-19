import { describe, expect, it, vi } from 'vitest'
import { existsSync, readFileSync } from 'node:fs'
import { resolve } from 'node:path'
import { loadIndex, makeMatchLoader, pairView, popcount } from './data'
import type { FrameRec, IndexDoc, MatchDoc } from './data'

function frame(f: number, v: number, h: [number, number][], t: 0 | 1 = 1): FrameRec {
  const mk = { d: [9, 90] as [number, number], poly: 0, v, h, V: 30, F: 27, E: 25.5 }
  return { f, t, tm: 0, ball: [40, 2], lh: 25, p: Array.from({ length: 10 }, (_, s) => [20 + s, s - 5, s % 2, 0] as [number, number, number, number]), m: [mk, { ...mk, v: 1023, h: [] }] }
}
const doc: MatchDoc = {
  match: 1, L: 104, W: 68, teams: [{ id: 5, name: 'Team' }], roles: ['LCB', 'RCB'], groups: ['Central Defender'],
  polys: [[10, -20, 10, 20, 60, 20, 60, -20]], frames: [frame(100, 0b1111111100, [[18.1, -3.2], [19.4, 4.4]])],
}

describe('pairView', () => {
  it('flags visible and hidden defenders from the bitmask and assigns fill-in spots in slot order', () => {
    const v = pairView(doc, doc.frames[0], 0)
    expect(v.players.map((p) => p.visible)).toEqual([false, false, true, true, true, true, true, true, true, true])
    expect(v.players[0].fill).toEqual([18.1, -3.2])
    expect(v.players[1].fill).toEqual([19.4, 4.4])
    expect(v.players[2].fill).toBeNull()
    expect(v.hidden).toBe(2)
    expect(v.players[0].role).toBe('LCB')
    expect(v.players[1].role).toBe('RCB')
  })
  it('errors are method minus truth, and a fully visible view has no hidden defenders', () => {
    const v = pairView(doc, doc.frames[0], 0)
    expect(v.errors).toEqual({ V: 5, F: 2, E: 0.5 })
    expect(v.heights.truth).toBe(25)
    const all = pairView(doc, doc.frames[0], 1)
    expect(all.hidden).toBe(0)
    expect(all.players.every((p) => p.visible && p.fill === null)).toBe(true)
  })
  it('reads the polygon as (a, b) pairs and refuses a camera view that is not there', () => {
    expect(pairView(doc, doc.frames[0], 0).polygon).toEqual([[10, -20], [10, 20], [60, 20], [60, -20]])
    expect(() => pairView(doc, doc.frames[0], 4)).toThrow(/camera view 5/)
  })
  it('popcount', () => {
    expect([0, 1, 3, 1023, 0b1010].map(popcount)).toEqual([0, 1, 2, 10, 2])
  })
})

describe('loading', () => {
  const index = { matches: [{ match: 1, file: 'm1.json' }, { match: 2, file: 'm2.json' }] } as unknown as IndexDoc
  it('loads a match once and remembers it', async () => {
    const f = vi.fn(async () => ({ ok: true, status: 200, json: async () => doc }))
    const load = makeMatchLoader(index, './', f)
    const a = await load(1); const b = await load(1)
    expect(a).toBe(b)
    expect(f).toHaveBeenCalledTimes(1)
    expect(f).toHaveBeenCalledWith('./data/m1.json')
  })
  it('rejects a match that is not in the index without fetching', async () => {
    const f = vi.fn()
    await expect(makeMatchLoader(index, './', f)(99)).rejects.toThrow(/not in the data/)
    expect(f).not.toHaveBeenCalled()
  })
  it('a failed load is reported and retried next time, not cached', async () => {
    let ok = false
    const f = vi.fn(async () => ({ ok, status: ok ? 200 : 404, json: async () => doc }))
    const load = makeMatchLoader(index, './', f)
    await expect(load(2)).rejects.toThrow(/404/)
    ok = true
    await expect(load(2)).resolves.toBe(doc)
    expect(f).toHaveBeenCalledTimes(2)
  })
  it('loadIndex asks for data/index.json under the base', async () => {
    const f = vi.fn(async () => ({ ok: true, status: 200, json: async () => ({ version: 1 }) }))
    await loadIndex('/x/', f)
    expect(f).toHaveBeenCalledWith('/x/data/index.json')
  })
})

// The built data files, when present (python scripts/visible_shape_media.py --explorer): the exported values reproduce the pooled numbers
const dataDir = resolve(__dirname, '../public/data')
describe.skipIf(!existsSync(resolve(dataDir, 'index.json')))('built data', () => {
  const index = JSON.parse(readFileSync(resolve(dataDir, 'index.json'), 'utf8')) as IndexDoc
  const docs = index.matches.map((m) => JSON.parse(readFileSync(resolve(dataDir, m.file), 'utf8')) as MatchDoc)
  it('pooled RMSE of the displayed views is 6.583 / 3.501 / 1.743 (all frames, corrected run) and each view has 5 camera views', () => {
    if (index.thinning.keep_every !== 1) return
    const sq = { V: 0, F: 0, E: 0 }; let n = 0
    for (const d of docs) for (const fr of d.frames) {
      expect(fr.m.length).toBe(5)
      for (let k = 0; k < 5; k++) {
        const e = pairView(d, fr, k).errors
        sq.V += e.V ** 2; sq.F += e.F ** 2; sq.E += e.E ** 2; n++
      }
    }
    expect(n).toBe(index.n_pairs)
    expect([sq.V, sq.F, sq.E].map((s) => Math.round(Math.sqrt(s / n) * 1000) / 1000)).toEqual([6.583, 3.501, 1.743])
  })
  it('the video frame is in the data with its exported line heights', () => {
    const vf = JSON.parse(readFileSync(resolve(__dirname, '../../outputs/media/video_frame.json'), 'utf8'))
    const d = docs.find((x) => x.match === vf.match_id)!
    const v = pairView(d, d.frames.find((f) => f.f === vf.frame)!, vf.mask_index)
    expect(v.heights).toEqual({ truth: vf.line_height.a.truth, V: vf.line_height.a.V, F: vf.line_height.a.F, E: vf.line_height.a.E })
  })
})
