// Selection logic: strata (depth third x hidden count), stepping through a match, and the address hash.
import type { FrameRec, MatchDoc } from './data'

export type Hidden = 'any' | 0 | 1 | 2 | 3 | 4 | 5            // 5 means five or more
export interface Stratum { third: 'any' | 0 | 1; hidden: Hidden }
export const ANY: Stratum = { third: 'any', hidden: 'any' }

export const MAX_HIDDEN_BUCKET = 5

export function hiddenBucket(n: number): Exclude<Hidden, 'any'> {
  return Math.min(n, MAX_HIDDEN_BUCKET) as Exclude<Hidden, 'any'>
}

/** The stratum a frame sits in under a given camera view. */
export function stratumOf(frame: FrameRec, mask: number): Stratum {
  return { third: frame.t, hidden: hiddenBucket(frame.m[mask].h.length) }
}

export function inStratum(frame: FrameRec, mask: number, s: Stratum): boolean {
  if (s.third !== 'any' && frame.t !== s.third) return false
  if (s.hidden !== 'any' && hiddenBucket(frame.m[mask].h.length) !== s.hidden) return false
  return true
}

export function framesInStratum(doc: MatchDoc, mask: number, s: Stratum): number[] {
  const out: number[] = []
  doc.frames.forEach((fr, i) => { if (inStratum(fr, mask, s)) out.push(i) })
  return out
}

/** Next (dir = 1) or previous (dir = -1) frame index in the stratum, wrapping around; null if the stratum is empty in this match.
 *  If the current frame is not in the stratum, the nearest member in that direction is returned. */
export function stepInStratum(doc: MatchDoc, current: number, mask: number, s: Stratum, dir: 1 | -1): number | null {
  const members = framesInStratum(doc, mask, s)
  if (members.length === 0) return null
  if (dir === 1) return members.find((i) => i > current) ?? members[0]
  for (let k = members.length - 1; k >= 0; k--) if (members[k] < current) return members[k]
  return members[members.length - 1]
}

export function frameIndexByNumber(doc: MatchDoc, frameNo: number): number {
  return doc.frames.findIndex((f) => f.f === frameNo)
}

/** The step 2 video frame, where the explorer opens: held-out match, frame, and camera view 1. */
export const START = { match: 1874553, frame: 22430, mask: 0 }

export interface Address { match: number; frame: number; mask: number }

/** "#match=1874553&frame=22430&view=1" (the camera view is shown as 1 to 5). */
export function formatHash(a: Address): string {
  return `#match=${a.match}&frame=${a.frame}&view=${a.mask + 1}`
}

export function parseHash(hash: string, fallback: Address = START): Address {
  const q = new URLSearchParams(hash.replace(/^#/, ''))
  const num = (k: string) => { const v = q.get(k); return v !== null && /^\d+$/.test(v) ? Number(v) : null }
  const match = num('match'), frame = num('frame'), view = num('view')
  return {
    match: match ?? fallback.match,
    frame: frame ?? fallback.frame,
    mask: view !== null && view >= 1 && view <= 5 ? view - 1 : fallback.mask,
  }
}
