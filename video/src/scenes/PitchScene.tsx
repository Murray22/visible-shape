import React from 'react';
import {Pitch} from '../Pitch';
import {C, SANS, easeInCubic, easeInOutCubic, easeOutBack, easeOutCubic, lerp, ramp} from '../theme';
import {LH, deepF, deepTruth, deepV, fmt1, fmtSigned1, frame, hidden, players, visibleP, Player} from '../data';
import {TL} from '../timeline';

// Panel geometry. The pitch is drawn rotated: own goal at the bottom, "higher" is up the screen.
// The view is the defensive 50 m and the middle of the pitch, so the defenders fill the panel.
export const PANEL = {x: 50, y: 60, w: 1100, h: 960};
const VIEW = {x0: -29.8, y0: 2, w: 59.6, h: 52}; // rotated viewBox, metres: lateral b in [-29.8, 29.8], a in [-2, 50]
export const S = PANEL.w / VIEW.w; // px per metre
const L = 104;
const W = 68;

/** Panel-local position (px) of a point given as a (m from own goal line) and b (lateral). */
export const px = (a: number, b: number) => ({x: (b - VIEW.x0) * S, y: (50 - a) * S});

const BX = 17.5; // lateral position of the live error bracket (17.5, not 19.5, since 2026-12-05: in frame 1874553/22430 a visible
// right back stands at b 21.1 on the true line, and the bracket and its label sat on him)
const BX2 = 27; // closing recap bracket
const TAG_B = -27.2; // left edge of the line tags
const LINE_H = 0.34;
const R = 1.2; // player radius, metres

const aToX = (a: number) => a - L / 2;
const between = (t: number, [t0, t1]: readonly [number, number]) => t >= t0 && t < t1;
const pulse = (t: number, [t0, t1]: readonly [number, number]) => {
  const p = ramp(t, t0, t1);
  return Math.sin(Math.PI * p);
};

export const Label: React.FC<{
  a: number;
  b: number;
  text: string;
  color: string;
  size?: number;
  num?: boolean;
  weight?: number;
  anchor?: 'left' | 'center' | 'right';
}> = ({a, b, text, color, size = 34, num, weight = 600, anchor = 'left'}) => {
  const p = px(a, b);
  const tx = anchor === 'center' ? '-50%' : anchor === 'right' ? '-100%' : '0';
  return (
    <div
      className="pt"
      style={{
        position: 'absolute',
        left: p.x,
        top: p.y,
        transform: `translate(${tx}, -50%)`,
        color,
        fontFamily: SANS,
        fontWeight: weight,
        fontVariantNumeric: num ? 'tabular-nums' : undefined,
        fontSize: size,
        lineHeight: 1,
        whiteSpace: 'nowrap',
      }}
    >
      {text}
    </div>
  );
};

/** Where the live bracket's number sits: beside the middle of a long bracket; past the end of a short one (under 4 m, so the
 *  number never covers the two lines it measures); the estimate's always below both lines. */
const bracketLabelA = (phase: Phase, truthA: number, endA: number) => {
  if (phase === 'E') return Math.min(truthA, endA) - 2.7;
  if (Math.abs(endA - truthA) >= 4) return (truthA + endA) / 2;
  return endA >= truthA ? endA + 2.7 : endA - 2.7;
};

/** One ring / dot that pops in with a small overshoot. */
const pop = (t: number, t0: number, dur = 0.3) => easeOutBack(ramp(t, t0, t0 + dur));

type Phase = 'V' | 'F' | 'E' | null;

export const PitchScene: React.FC<{t: number}> = ({t}) => {
  const truthA = LH.truth;

  // --- camera polygon ---
  const poly = frame.donor_polygon.display_xy;
  const drop1 = ramp(t, TL.polyDrop1[0], TL.polyDrop1[1]);
  const lift1 = ramp(t, TL.polyLift1[0], TL.polyLift1[1]);
  const drop2 = ramp(t, TL.polyDrop2[0], TL.polyDrop2[1]);
  const lift2 = ramp(t, TL.polyLift2[0], TL.polyLift2[1]);
  let polyOffset = 90; // metres along +x = up the screen
  let polyOn = false;
  if (t < TL.polyLift1[0]) {
    polyOffset = 90 * (1 - easeOutCubic(drop1));
    polyOn = t >= TL.polyDrop1[0];
  } else if (t < TL.polyLift1[1]) {
    polyOffset = 90 * easeInCubic(lift1);
    polyOn = true;
  } else if (t >= TL.polyDrop2[0] && t < TL.polyLift2[0]) {
    polyOffset = 90 * (1 - easeOutCubic(drop2));
    polyOn = true;
  } else if (t >= TL.polyLift2[0] && t < TL.polyLift2[1]) {
    polyOffset = 90 * easeInCubic(lift2);
    polyOn = true;
  }
  const polyPath = poly.map((p, i) => `${i ? 'L' : 'M'} ${p[0]} ${p[1]}`).join(' ') + ' Z';

  // --- which defenders are shown as hidden ---
  const hiddenShown = (t >= TL.hide1 && t < TL.rewind[0]) || t >= TL.hide2;
  const hideP = (idx: number) => pop(t, (t < TL.rewind[0] ? TL.hide1 : TL.hide2) + idx * 0.1, 0.25);

  // --- line heights over time ---
  const recapV = easeInOutCubic(ramp(t, TL.recapV[0], TL.recapV[1]));
  const vRise2 = easeOutCubic(ramp(t, TL.vRise[0], TL.vRise[1]));
  const vJump1 = easeOutCubic(ramp(t, TL.vJump1[0], TL.vJump1[1]));
  const rewind = easeInOutCubic(ramp(t, TL.rewind[0], TL.rewind[1]));
  let vA: number | null = null;
  if (t >= TL.vJump1[0] && t < TL.rewind[0]) vA = lerp(truthA, LH.V, vJump1);
  else if (t >= TL.rewind[0] && t < TL.rewind[1]) vA = lerp(LH.V, truthA, rewind);
  else if (t >= TL.vRise[0]) vA = lerp(truthA, LH.V, vRise2);

  const fMove = easeInOutCubic(ramp(t, TL.fLine[0], TL.fLine[1]));
  const fA = t >= TL.fLine[0] ? lerp(LH.V, LH.F, fMove) : null;
  const eMove = easeInOutCubic(ramp(t, TL.eLine[0], TL.eLine[1]));
  const eA = t >= TL.eLine[0] ? lerp(LH.F, LH.E, eMove) : null;
  const dim = easeInOutCubic(ramp(t, TL.linesDim[0], TL.linesDim[1]));
  const dimV = dim * (1 - recapV);

  // --- the live bracket: from the true line to whichever measured line is active ---
  let phase: Phase = null;
  let bracketA: number | null = null;
  if (t >= TL.vJump1[0] && t < TL.rewind[0]) {
    phase = 'V';
    bracketA = vA;
  } else if (t >= TL.vRise[0] && t < TL.fLine[0]) {
    phase = 'V';
    bracketA = vA;
  } else if (t >= TL.fLine[0] && t < TL.eLine[0]) {
    phase = 'F';
    bracketA = fA;
  } else if (t >= TL.eLine[0]) {
    phase = 'E';
    bracketA = eA;
  }
  const phaseColor = phase === 'V' ? C.visible : phase === 'F' ? C.fill : C.estimate;
  let bracketLabel: string | null = null;
  if (phase === 'V' && (between(t, [TL.vLabel1, TL.rewind[0]]) || (t >= TL.vLabel2 && t < TL.fLine[0])))
    bracketLabel = fmtSigned1(frame.line_error_vs_truth.V) + ' m';
  if (phase === 'F' && t >= TL.fLabel) bracketLabel = fmtSigned1(frame.line_error_vs_truth.F) + ' m';
  if (phase === 'E' && t >= TL.eLabel) bracketLabel = fmtSigned1(frame.line_error_vs_truth.E) + ' m';
  const bracketW =
    0.3 * (1 + 1.2 * pulse(t, TL.bracketPulse1) + 1.2 * pulse(t, TL.bracketPulse2) + 1.2 * pulse(t, TL.closingPulse) + 1.2 * pulse(t, TL.closingPulse2));

  // --- rings, markers ---
  const truthRingsOn = t >= TL.ringsTruth && t < TL.fillMarkers;
  const truthRingsDimmed = t >= TL.vRise[0];
  const visRingsOn = t >= TL.ringsVisible && t < TL.fLine[0];
  const fillRingsOn = t >= TL.ringsFill && t < TL.pulses;
  const rank = (ids: number[], p: Player) => ids.indexOf(p.player_id);
  const fillDimP = ramp(t, TL.fillDim[0], TL.fillDim[1]) * (1 - ramp(t, TL.fillUndim[0], TL.fillUndim[1]));
  const fillMarkersOn = t >= TL.fillMarkers;
  const dashed = '0.55 0.5';

  const dimLen = ramp(t, TL.dimension[0], TL.dimension[1]) * (1 - ramp(t, TL.dimensionOut[0], TL.dimensionOut[1]));
  const dimLabelOn = t >= TL.dimension[1] && t < TL.dimensionOut[0];

  // a measured line: solid, or dashed (the fill-in), always at its true height
  const lineEl = (a: number, color: string, op: number, h = LINE_H, dash?: string) => (
    <line x1={aToX(a)} y1={-W / 2 - 1} x2={aToX(a)} y2={W / 2 + 1} stroke={color} strokeWidth={h} opacity={op} strokeDasharray={dash} />
  );

  const pulseTargets = [...visibleP.map((p) => ({x: p.x, y: p.y})), {x: frame.ball.x, y: frame.ball.y}];

  // tags: name each line directly, with a leader tick. Visible-only's tag goes above its line; fill-in's goes above its line when the
  // two are far enough apart that its tag clears the visible-only line (4.5 m), else below (in the original frame they were 0.3 m apart). The true and
  // estimate tags sit on opposite sides.
  const tagsVF = t >= TL.tagsVF[0] && t < TL.tagsVF[1];
  const tagsTE = t >= TL.tagsTE;
  const tagV = t >= TL.recapV[0];
  const tick = (aLine: number, aTag: number, color: string) => (
    <line x1={aToX(aLine)} y1={TAG_B + 0.3} x2={aToX(aTag)} y2={TAG_B + 0.3} stroke={color} strokeWidth={0.2} />
  );
  const vTagA = LH.V + 2.7;
  const fTagA = LH.V - LH.F >= 4.5 ? LH.F + 2.7 : LH.F - 2.7;
  const tTagA = truthA + 2.7;
  const eTagA = LH.E - 2.7;

  const hiddenLabelsOn = t >= TL.hide2 + 0.3 && t < TL.fillMarkers + 0.3 && hiddenShown;
  const fillLabelsOn = (t >= TL.fillMarkers + 0.6 && t < TL.fillDim[0]) || t >= TL.fillUndim[1];
  const connectorW = 0.2 + 0.25 * pulse(t, TL.connectorPulse);

  return (
    <div style={{position: 'absolute', inset: 0}}>
      <Pitch
        length={L}
        width={W}
        viewBox={`${VIEW.x0} ${VIEW.y0} ${VIEW.w} ${VIEW.h}`}
        transform="rotate(-90)"
        surround={C.panel}
        grass="#171D24"
        line="rgba(255,255,255,0.22)"
        style={{position: 'absolute', left: 0, top: 0, width: PANEL.w, height: PANEL.h, display: 'block'}}
      >
        {/* measured lines, back to front */}
        {vA !== null && lineEl(vA, C.visible, 1 - 0.65 * dimV, LINE_H * (1 - 0.3 * dimV))}
        {fA !== null && lineEl(fA, C.fill, 1 - 0.65 * dim, LINE_H * (1 - 0.3 * dim), '1.6 0.9')}
        {lineEl(truthA, C.truth, 1)}
        {eA !== null && lineEl(eA, C.estimate, 1)}

        {/* line-tag leader ticks */}
        {tagsVF && (
          <g>
            {tick(LH.V, vTagA, C.visible)}
            {tick(LH.F, fTagA, C.fill)}
          </g>
        )}
        {tagsTE && (
          <g>
            {tick(truthA, tTagA, C.truth)}
            {tick(LH.E, eTagA, C.estimate)}
          </g>
        )}
        {tagV && <g opacity={recapV}>{tick(LH.V, vTagA, C.visible)}</g>}

        {/* live error bracket */}
        {bracketA !== null && (
          <g stroke={phaseColor} strokeWidth={bracketW} fill="none">
            <line x1={aToX(truthA)} y1={BX} x2={aToX(bracketA)} y2={BX} />
            <line x1={aToX(truthA)} y1={BX - 0.9} x2={aToX(truthA)} y2={BX + 0.9} />
            <line x1={aToX(bracketA)} y1={BX - 0.9} x2={aToX(bracketA)} y2={BX + 0.9} />
          </g>
        )}

        {/* closing recap: the visible-only error once more */}
        {t >= TL.recapBracket && (
          <g stroke={C.visible} strokeWidth={0.3} fill="none">
            <line x1={aToX(truthA)} y1={BX2} x2={aToX(truthA + (LH.V - truthA) * easeOutCubic(ramp(t, TL.recapBracket, TL.recapBracket + 0.5)))} y2={BX2} />
            <line x1={aToX(truthA)} y1={BX2 - 0.9} x2={aToX(truthA)} y2={BX2 + 0.9} />
            <line x1={aToX(truthA + (LH.V - truthA) * easeOutCubic(ramp(t, TL.recapBracket, TL.recapBracket + 0.5)))} y1={BX2 - 0.9} x2={aToX(truthA + (LH.V - truthA) * easeOutCubic(ramp(t, TL.recapBracket, TL.recapBracket + 0.5)))} y2={BX2 + 0.9} />
          </g>
        )}

        {/* truth dimension: distance from the own goal line */}
        {dimLen > 0 && (
          <g stroke={C.truth} strokeWidth={0.3} fill="none">
            <line x1={aToX(0)} y1={-28.4} x2={aToX(truthA * dimLen)} y2={-28.4} />
            <line x1={aToX(0)} y1={-29.3} x2={aToX(0)} y2={-27.5} />
            <line x1={aToX(truthA * dimLen)} y1={-29.3} x2={aToX(truthA * dimLen)} y2={-27.5} />
          </g>
        )}

        {/* camera view */}
        {polyOn && (
          <g transform={`translate(${polyOffset} 0)`}>
            <path d={`M -90 -70 H 90 V 70 H -90 Z ${polyPath}`} fill="rgba(8,10,14,0.55)" fillRule="evenodd" />
            <path d={polyPath} fill="none" stroke="#E4E9EF" strokeWidth={0.28} strokeLinejoin="round" />
          </g>
        )}

        {/* rings on the deepest four */}
        {truthRingsOn &&
          players
            .filter((p) => deepTruth.includes(p.player_id))
            .map((p) => {
              const s = pop(t, TL.ringsTruth + rank(deepTruth, p) * 0.35);
              return (
                <circle key={p.player_id} cx={p.x} cy={p.y} r={(R + 0.8) * s} fill="none" stroke={C.truth} strokeWidth={0.4}
                  strokeDasharray={truthRingsDimmed ? dashed : undefined} opacity={truthRingsDimmed ? 0.35 : 1} />
              );
            })}
        {visRingsOn &&
          visibleP
            .filter((p) => deepV.includes(p.player_id))
            .map((p) => (
              <circle key={p.player_id} cx={p.x} cy={p.y} r={(R + 0.8) * pop(t, TL.ringsVisible + rank(deepV, p) * 0.15)} fill="none" stroke={C.visible} strokeWidth={0.4} />
            ))}
        {fillRingsOn &&
          players
            .filter((p) => deepF.includes(p.player_id))
            .map((p) => {
              const x = p.visible ? p.x : (p.fill_x as number);
              const y = p.visible ? p.y : (p.fill_y as number);
              return (
                <circle key={p.player_id} cx={x} cy={y} r={(R + 0.8) * pop(t, TL.ringsFill + rank(deepF, p) * 0.15)} fill="none" stroke={C.fill} strokeWidth={0.4} opacity={1 - 0.7 * fillDimP} />
              );
            })}

        {/* the defenders */}
        {visibleP.map((p) => (
          <circle key={p.player_id} cx={p.x} cy={p.y} r={R} fill={C.player} stroke={C.panel} strokeWidth={0.15} />
        ))}
        {hidden.map((p, i) =>
          hiddenShown ? (
            <circle key={p.player_id} cx={p.x} cy={p.y} r={R * (0.6 + 0.4 * hideP(i))} fill="none"
              stroke={t >= TL.fillMarkers ? C.faint : C.player} strokeWidth={0.3} strokeDasharray={dashed} />
          ) : (
            <circle key={p.player_id} cx={p.x} cy={p.y} r={R} fill={C.player} stroke={C.panel} strokeWidth={0.15} />
          ),
        )}
        <circle cx={frame.ball.x} cy={frame.ball.y} r={0.7} fill="#FFFFFF" stroke={C.panel} strokeWidth={0.15} />

        {/* fill-in markers and connectors */}
        {fillMarkersOn &&
          hidden.map((p, i) => {
            const t0 = TL.fillMarkers + i * 0.35;
            const s = pop(t, t0);
            const c = ramp(t, t0 + 0.25, t0 + 0.65);
            const fx = p.fill_x as number;
            const fy = p.fill_y as number;
            return (
              <g key={p.player_id} opacity={1 - 0.65 * fillDimP}>
                {c > 0 && (
                  <line x1={p.x} y1={p.y} x2={lerp(p.x, fx, easeOutCubic(c))} y2={lerp(p.y, fy, easeOutCubic(c))} stroke={C.fill} strokeWidth={connectorW} strokeDasharray="0.7 0.55" />
                )}
                <circle cx={fx} cy={fy} r={R * s} fill={C.fill} stroke={C.panel} strokeWidth={0.15} />
              </g>
            );
          })}

        {/* the estimator reads: expanding rings around everything it can see */}
        {t >= TL.pulses &&
          t < TL.eLine[0] &&
          pulseTargets.map((q, i) => {
            const p = ramp(t, TL.pulses + i * 0.14, TL.pulses + i * 0.14 + 0.8);
            if (p <= 0 || p >= 1) return null;
            return <circle key={i} cx={q.x} cy={q.y} r={R + 0.3 + easeOutCubic(p) * 2.8} fill="none" stroke={C.estimate} strokeWidth={0.32} opacity={1 - p} />;
          })}
      </Pitch>

      {/* text labels (HTML so the layout check can measure them) */}
      {dimLabelOn && <Label a={truthA / 2 + 2.2} b={-26.6} text={`${fmt1(truthA)} m`} color={C.truth} size={44} num />}
      {dimLabelOn && <Label a={truthA / 2 - 1.6} b={-26.6} text="from own goal line" color={C.muted} size={30} weight={400} />}
      {bracketLabel && bracketA !== null && (
        <Label a={bracketLabelA(phase, truthA, bracketA)} b={BX + 1.3} text={bracketLabel} color={phaseColor} size={48} num />
      )}
      {t >= TL.recapBracket + 0.5 && (
        <Label a={(truthA + LH.V) / 2} b={BX2 - 1.3} text={fmtSigned1(frame.line_error_vs_truth.V) + ' m'} color={C.visible} size={48} num anchor="right" />
      )}
      {tagsVF && (
        <>
          <Label a={vTagA} b={TAG_B + 0.9} text="visible only" color={C.visible} size={42} />
          <Label a={fTagA} b={TAG_B + 0.9} text="fill-in" color={C.fill} size={42} />
        </>
      )}
      {tagsTE && (
        <>
          <Label a={tTagA} b={TAG_B + 0.9} text="true" color={C.truth} size={42} />
          <Label a={eTagA} b={TAG_B + 0.9} text="estimate" color={C.estimate} size={42} />
        </>
      )}
      {tagV && <Label a={vTagA} b={TAG_B + 0.9} text="visible only" color={C.visible} size={42} />}
      {hiddenLabelsOn &&
        hidden.map((p) => <Label key={p.player_id} a={p.a - 3.2} b={p.b} text={p.role_acronym} color={C.muted} size={32} anchor="center" />)}
      {fillLabelsOn &&
        hidden.map((p) => {
          // put the role label on the side of the marker away from its connector, so the line never crosses the text
          const fa = p.fill_a as number;
          const fb = p.fill_b as number;
          const da = p.a - fa;
          const db = p.b - fb;
          const n = Math.hypot(da, db) || 1;
          return <Label key={p.player_id} a={fa - (da / n) * 3.2} b={fb - (db / n) * 3.2} text={p.role_acronym} color={C.fill} size={34} anchor="center" />;
        })}
    </div>
  );
};
