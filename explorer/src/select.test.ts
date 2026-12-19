import { describe, expect, it } from 'vitest'
import type { FrameRec, MatchDoc } from './data'
import { ANY, formatHash, framesInStratum, hiddenBucket, inStratum, parseHash, START, stepInStratum, stratumOf } from './select'

// frames: (third, hidden count under view 0, hidden count under view 1)
function mk(spec: [0 | 1, number, number][]): MatchDoc {
  const frames: FrameRec[] = spec.map(([t, h0, h1], i) => ({
    f: 100 + 10 * i, t, tm: 0, ball: [30, 0], lh: 20, p: [],
    m: [h0, h1].map((n) => ({ d: [0, 0] as [number, number], poly: 0, v: 0, h: Array.from({ length: n }, () => [0, 0] as [number, number]), V: 0, F: 0, E: 0 })),
  }))
  return { match: 1, L: 104, W: 68, teams: [], roles: [], groups: [], polys: [], frames }
}
// index:           0        1        2        3        4        5
const doc = mk([[1, 3, 0], [0, 3, 1], [1, 0, 3], [1, 3, 3], [1, 7, 2], [0, 3, 3]])

describe('strata', () => {
  it('hidden counts of five or more share one bucket', () => {
    expect([0, 4, 5, 6, 9].map(hiddenBucket)).toEqual([0, 4, 5, 5, 5])
  })
  it('a frame matches on depth third and on hidden count under the chosen view', () => {
    const fr = doc.frames[0]
    expect(inStratum(fr, 0, { third: 1, hidden: 3 })).toBe(true)
    expect(inStratum(fr, 1, { third: 1, hidden: 3 })).toBe(false)     // view 2 hides none here
    expect(inStratum(fr, 0, { third: 0, hidden: 3 })).toBe(false)
    expect(inStratum(doc.frames[4], 0, { third: 'any', hidden: 5 })).toBe(true)
    expect(inStratum(fr, 0, ANY)).toBe(true)
  })
  it('stratumOf gives the stratum a frame sits in', () => {
    expect(stratumOf(doc.frames[4], 0)).toEqual({ third: 1, hidden: 5 })
    expect(stratumOf(doc.frames[1], 1)).toEqual({ third: 0, hidden: 1 })
  })
  it('lists the member indices', () => {
    expect(framesInStratum(doc, 0, { third: 1, hidden: 3 })).toEqual([0, 3])
    expect(framesInStratum(doc, 1, { third: 'any', hidden: 3 })).toEqual([2, 3, 5])
  })
})

describe('stepInStratum', () => {
  const s = { third: 1 as const, hidden: 3 as const }                  // under view 0 the members are frames 0 and 3
  it('goes to the next and previous member', () => {
    expect(stepInStratum(doc, 0, 0, s, 1)).toBe(3)
    expect(stepInStratum(doc, 3, 0, s, -1)).toBe(0)
  })
  it('wraps around at both ends', () => {
    expect(stepInStratum(doc, 3, 0, s, 1)).toBe(0)
    expect(stepInStratum(doc, 0, 0, s, -1)).toBe(3)
  })
  it('from a frame outside the stratum it lands on the nearest member in that direction', () => {
    expect(stepInStratum(doc, 1, 0, s, 1)).toBe(3)
    expect(stepInStratum(doc, 2, 0, s, -1)).toBe(0)
    expect(stepInStratum(doc, 5, 0, s, 1)).toBe(0)
  })
  it('never returns a frame outside the stratum, and returns null for an empty one', () => {
    for (let cur = 0; cur < 6; cur++) for (const dir of [1, -1] as const) {
      const n = stepInStratum(doc, cur, 0, s, dir)!
      expect(inStratum(doc.frames[n], 0, s)).toBe(true)
    }
    expect(stepInStratum(doc, 0, 0, { third: 0, hidden: 0 }, 1)).toBeNull()
  })
  it('with no filter it simply steps frame by frame', () => {
    expect(stepInStratum(doc, 2, 0, ANY, 1)).toBe(3)
    expect(stepInStratum(doc, 0, 0, ANY, -1)).toBe(5)
  })
})

describe('address hash', () => {
  it('round-trips, showing the camera view as 1 to 5', () => {
    const a = { match: 1899585, frame: 11330, mask: 2 }
    expect(formatHash(a)).toBe('#match=1899585&frame=11330&view=3')
    expect(parseHash(formatHash(a))).toEqual(a)
  })
  it('falls back to the opening frame for a missing or bad hash', () => {
    expect(parseHash('')).toEqual(START)
    expect(parseHash('#match=abc&frame=-3&view=9')).toEqual(START)
    expect(parseHash('#view=5')).toEqual({ ...START, mask: 4 })
  })
})
