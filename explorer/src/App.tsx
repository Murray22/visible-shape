import { useEffect, useMemo, useRef, useState } from 'react'
import { Pitch } from './Pitch'
import { loadIndex, makeMatchLoader, pairView } from './data'
import type { IndexDoc, MatchDoc, PairView } from './data'
import { ANY, formatHash, frameIndexByNumber, framesInStratum, parseHash, START, stepInStratum, stratumOf } from './select'
import type { Hidden, Stratum } from './select'
import { fmt, fmtInt, fmtSigned, THIRD_NAME } from './format'
import { LINES } from './lines'

const BASE = import.meta.env.BASE_URL

function matchLabel(m: IndexDoc['matches'][number]): string {
  return `${m.match}: ${m.teams.join(' / ')} (${fmtInt(m.n_frames)} frames)`
}

export function App() {
  const [index, setIndex] = useState<IndexDoc | null>(null)
  const [error, setError] = useState<string | null>(null)
  const [addr, setAddr] = useState(() => parseHash(window.location.hash))
  const [doc, setDoc] = useState<MatchDoc | null>(null)
  const [stratum, setStratum] = useState<Stratum>(ANY)
  const loader = useRef<ReturnType<typeof makeMatchLoader> | null>(null)

  useEffect(() => {
    loadIndex(BASE)
      .then((ix) => { loader.current = makeMatchLoader(ix, BASE); setIndex(ix) })
      .catch((e: Error) => setError(`${e.message}. Build the data first: python scripts/visible_shape_media.py --explorer`))
  }, [])

  // load the chosen match; an unknown match falls back to the opening one
  useEffect(() => {
    if (!index || !loader.current) return
    let live = true
    const known = index.matches.some((m) => m.match === addr.match)
    const want = known ? addr.match : (index.matches.some((m) => m.match === START.match) ? START.match : index.matches[0].match)
    loader.current(want)
      .then((d) => {
        if (!live) return
        setDoc(d)
        if (!known || frameIndexByNumber(d, addr.frame) < 0) setAddr({ match: d.match, frame: d.frames[0].f, mask: addr.mask })
      })
      .catch((e: Error) => live && setError(e.message))
    return () => { live = false }
  }, [index, addr.match]) // eslint-disable-line react-hooks/exhaustive-deps

  useEffect(() => { window.history.replaceState(null, '', formatHash(addr)) }, [addr])

  const idx = doc ? frameIndexByNumber(doc, addr.frame) : -1
  const frame = doc && idx >= 0 ? doc.frames[idx] : null
  const view: PairView | null = useMemo(() => (doc && frame ? pairView(doc, frame, addr.mask) : null), [doc, frame, addr.mask])

  if (error) return <Shell><p className="notice" role="alert">{error}</p></Shell>
  if (!index || !doc || !frame || !view) return <Shell><p className="notice">Loading...</p></Shell>

  const goto = (i: number | null) => { if (i !== null && doc.frames[i]) setAddr({ ...addr, frame: doc.frames[i].f }) }
  const members = framesInStratum(doc, addr.mask, stratum)
  const L = doc.L, W = doc.W
  const sy = (a: number) => L / 2 - a                        // pitch height -> drawing y
  const team = doc.teams[frame.tm]?.name ?? 'unknown team'
  const thinned = index.thinning.keep_every > 1

  return (
    <Shell>
      <div className="controls glass">
        <label className="field">
          <span className="label">Match</span>
          <select data-testid="match-select" value={doc.match} onChange={(e) => setAddr({ match: Number(e.target.value), frame: -1, mask: addr.mask })}>
            {index.matches.map((m) => <option key={m.match} value={m.match}>{matchLabel(m)}</option>)}
          </select>
        </label>
        <div className="field grow">
          <span className="label">Frame {frame.f} <span className="dim">({idx + 1} of {fmtInt(doc.frames.length)} in this match)</span></span>
          <input data-testid="frame-slider" type="range" min={0} max={doc.frames.length - 1} value={idx}
                 aria-label="Frame within the match" onChange={(e) => goto(Number(e.target.value))} />
        </div>
        <div className="field">
          <span className="label">Camera view</span>
          <div className="seg" role="group" aria-label="Camera view">
            {[0, 1, 2, 3, 4].map((k) => (
              <button key={k} type="button" data-testid={`mask-${k + 1}`} aria-pressed={addr.mask === k}
                      onClick={() => setAddr({ ...addr, mask: k })}>{k + 1}</button>
            ))}
          </div>
        </div>
      </div>

      <div className="main">
        <div className="pitch-wrap">
          <Pitch length={L} width={W}>
            <defs>
              <clipPath id="pitch-clip"><rect x={-W / 2} y={-L / 2} width={W} height={L} /></clipPath>
            </defs>
            <polygon data-testid="camera-polygon" clipPath="url(#pitch-clip)" className="camera"
                     points={view.polygon.map(([a, b]) => `${b},${sy(a)}`).join(' ')} />
            {[...LINES].reverse().map((ln) => {
              const h = ln.key === 'truth' ? view.heights.truth : view.heights[ln.key]
              return <line key={ln.key} data-testid={`line-${ln.key}`} x1={-W / 2} x2={W / 2} y1={sy(h)} y2={sy(h)}
                           stroke={ln.color} strokeWidth={ln.key === 'truth' ? 0.5 : 0.4} strokeDasharray={ln.dash} />
            })}
            {view.players.filter((p) => !p.visible && p.fill).map((p, k) => (
              <line key={`c${k}`} className="connector" x1={p.b} y1={sy(p.a)} x2={p.fill![1]} y2={sy(p.fill![0])} />
            ))}
            {view.players.filter((p) => !p.visible && p.fill).map((p, k) => (
              <circle key={`f${k}`} className="fillspot" cx={p.fill![1]} cy={sy(p.fill![0])} r={0.75} />
            ))}
            {view.players.map((p, k) => (
              <g key={k} data-testid={p.visible ? 'player-visible' : 'player-hidden'}>
                <title>{`${p.role}${p.visible ? '' : ' (hidden)'}: ${p.a.toFixed(1)} m from own goal line`}</title>
                <circle className={p.visible ? 'pl vis' : 'pl hid'} cx={p.b} cy={sy(p.a)} r={1} />
                <text className="role" x={p.b + 1.4} y={sy(p.a) + 0.6}>{p.role}</text>
              </g>
            ))}
            <circle data-testid="ball" className="ball" cx={view.ball[1]} cy={sy(view.ball[0])} r={0.85} />
          </Pitch>
          <p className="cap">Own goal at the bottom. Heights are metres up the pitch from the own goal line.</p>
        </div>

        <div className="side">
          <section className="glass panel" aria-label="Lines and readout" data-testid="readout">
            <h2>Lines <span className="dim">(one frame, one camera view)</span></h2>
            <table>
              <thead><tr><th scope="col">Line</th><th scope="col" className="num">Height (m)</th><th scope="col" className="num">Error (m)</th></tr></thead>
              <tbody>
                {LINES.map((ln) => (
                  <tr key={ln.key} data-row={ln.key}>
                    <th scope="row">
                      <svg className="swatch" viewBox="0 0 24 6" aria-hidden="true"><line x1="0" x2="24" y1="3" y2="3" stroke={ln.color} strokeWidth="2.4" strokeDasharray={ln.dash ? ln.dash.split(' ').map((n) => Number(n) * 3).join(' ') : undefined} /></svg>
                      <span>{ln.label}</span><small>{ln.note}</small>
                    </th>
                    <td className="num" data-testid={`val-${ln.key}`}>{fmt(view.heights[ln.key])}</td>
                    <td className="num" data-testid={`err-${ln.key}`}>{ln.key === 'truth' ? '–' : fmtSigned(view.errors[ln.key])}</td>
                  </tr>
                ))}
              </tbody>
            </table>
            <p className="dim small">Error = line minus true line; plus means the line sits higher up the pitch than the truth.</p>
          </section>

          <section className="glass panel strat" aria-label="Step through frames">
            <h2>Step through frames like this</h2>
            <div className="row">
              <select aria-label="Ball position" data-testid="stratum-third" value={String(stratum.third)}
                      onChange={(e) => setStratum({ ...stratum, third: e.target.value === 'any' ? 'any' : (Number(e.target.value) as 0 | 1) })}>
                <option value="any">Any ball position</option>
                <option value="0">Ball in own third</option>
                <option value="1">Ball in middle third</option>
              </select>
              <select aria-label="Hidden defenders" data-testid="stratum-hidden" value={String(stratum.hidden)}
                      onChange={(e) => setStratum({ ...stratum, hidden: e.target.value === 'any' ? 'any' : (Number(e.target.value) as Hidden) })}>
                <option value="any">Any number hidden</option>
                {[0, 1, 2, 3, 4].map((n) => <option key={n} value={n}>{n} hidden</option>)}
                <option value="5">5 or more hidden</option>
              </select>
              <button type="button" className="btn" data-testid="prev" disabled={members.length === 0}
                      onClick={() => goto(stepInStratum(doc, idx, addr.mask, stratum, -1))}>Previous</button>
              <button type="button" className="btn" data-testid="next" disabled={members.length === 0}
                      onClick={() => goto(stepInStratum(doc, idx, addr.mask, stratum, 1))}>Next</button>
              <button type="button" className="btn ghost" data-testid="match-this"
                      onClick={() => setStratum(stratumOf(frame, addr.mask))}>Same as this frame</button>
            </div>
            <span className="dim" data-testid="stratum-count">{members.length === 0 ? 'No frame in this match fits.' : `${fmtInt(members.length)} frames in this match fit.`}</span>
          </section>

          <section className="glass panel" aria-label="This frame" data-testid="frame-info">
            <h2>This frame</h2>
            <ul>
              <li>{team} defending, ball in the {THIRD_NAME[frame.t]}.</li>
              <li><strong>{view.hidden}</strong> of 10 outfield defenders are hidden in this view{view.hidden === 0 ? ', so visible-only equals the truth' : ''}.</li>
              <li>The shaded camera view was recorded in match {view.donor.match}, frame {view.donor.frame}, with the ball near the same spot.</li>
            </ul>
          </section>

          <section className="glass panel" aria-label="How to read it">
            <h2>How to read it</h2>
            <p>Line height is the average distance from the own goal line of the four deepest outfield defenders. In these frames every defender is tracked, so the true line is known. A simulated camera view hides the defenders outside the shaded area.</p>
            <p>Hidden defenders are drawn as outlines where they really stood. A thin line leads to the spot where the fill-in puts them.</p>
            <p className="dim small" data-testid="pooled">
              Over all {fmtInt(index.n_pairs)} {thinned ? 'views shown' : 'held-out views'}, the typical error (RMSE) is {index.pooled_rmse_m.V.toFixed(3)} m for visible-only, {index.pooled_rmse_m.F.toFixed(3)} m for fill-in and {index.pooled_rmse_m.E.toFixed(3)} m for the estimate. {thinned ? `Showing every ${index.thinning.keep_every}th frame of each match.` : 'Every frame is shown.'} Estimates for each match come from a model fitted on the other 19 matches. The camera views here are drawn with the spec-literal seed, so fill-in and estimate read 0.02 m below the paper's Table 1 (3.52 and 1.76 m), which uses the pre-registered run's draws.
            </p>
          </section>
        </div>
      </div>
    </Shell>
  )
}

function Shell({ children }: { children: React.ReactNode }) {
  return (
    <div className="app">
      <header>
        <h1>Defensive line height: what the camera misses</h1>
        <p>Pick a full-view frame and a camera view. The true line is compared with what visible-only, fill-in and the estimate would report.</p>
      </header>
      {children}
      <footer>
        <p>Tracking and event data: SkillCorner Open Data.</p>
        <p>Limits: own-third errors are lower bounds; no claim is made for the attacking third.</p>
      </footer>
    </div>
  )
}
